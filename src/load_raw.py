from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable, Sequence
from uuid import UUID, uuid4

import pandas as pd
import psycopg
from dotenv import load_dotenv
from psycopg import sql
from psycopg.connection import Connection


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA_DIR = PROJECT_ROOT / "dados"

DDL_FILES = [
    PROJECT_ROOT / "sql" / "raw" / "001_create_raw_tables.sql",
    PROJECT_ROOT / "sql" / "audit" / "001_create_processed_files.sql",
]

AUDIT_COLUMNS = [
    "source_file",
    "source_row_number",
    "loaded_at",
    "batch_id",
    "row_hash",
]

RAW_TABLES = [
    "clientes",
    "produtos",
    "vendedores",
    "pedidos",
    "itens_pedido",
    "pagamentos",
    "estoque",
]


@dataclass(frozen=True)
class FileSpec:
    pattern: str
    table: str
    columns: tuple[str, ...]
    required: bool = True


FILE_SPECS = [
    FileSpec(
        pattern="clientes.csv",
        table="clientes",
        columns=(
            "cliente_id",
            "nome",
            "cpf_cnpj",
            "tipo_pessoa",
            "cidade",
            "estado",
            "data_cadastro",
            "situacao",
        ),
    ),
    FileSpec(
        pattern="produtos.csv",
        table="produtos",
        columns=(
            "produto_id",
            "descricao",
            "categoria",
            "fornecedor",
            "unidade",
            "preco_custo",
            "preco_venda",
            "estoque_minimo",
            "situacao",
        ),
    ),
    FileSpec(
        pattern="vendedores.csv",
        table="vendedores",
        columns=(
            "vendedor_id",
            "nome",
            "equipe",
            "cidade_base",
            "data_admissao",
            "percentual_comissao",
            "situacao",
        ),
    ),
    FileSpec(
        pattern="pedidos_*.csv",
        table="pedidos",
        columns=(
            "pedido_id",
            "cliente_id",
            "vendedor_id",
            "data_pedido",
            "status",
            "forma_pagamento",
            "quantidade_parcelas",
            "valor_produtos",
            "valor_desconto",
            "valor_frete",
            "valor_total",
        ),
    ),
    FileSpec(
        pattern="itens_pedido_*.csv",
        table="itens_pedido",
        columns=(
            "pedido_id",
            "sequencia",
            "produto_id",
            "quantidade",
            "valor_unitario",
            "valor_bruto",
            "valor_desconto",
            "valor_liquido",
            "custo_unitario",
        ),
    ),
    FileSpec(
        pattern="pagamentos_*.csv",
        table="pagamentos",
        columns=(
            "pagamento_id",
            "pedido_id",
            "numero_parcela",
            "data_vencimento",
            "data_pagamento",
            "valor_parcela",
            "valor_pago",
            "forma_pagamento",
            "status",
        ),
    ),
    FileSpec(
        pattern="estoque_*.csv",
        table="estoque",
        columns=(
            "produto_id",
            "data_estoque",
            "local_id",
            "local_descricao",
            "quantidade_disponivel",
            "quantidade_reservada",
            "quantidade_total",
            "custo_medio",
        ),
    ),
]


@dataclass(frozen=True)
class DiscoveredFile:
    path: Path
    spec: FileSpec


@dataclass(frozen=True)
class ProcessedFile:
    file_hash: str
    row_count: int
    status: str


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=(
            "Carrega os CSVs na camada RAW de forma idempotente, "
            "preservando os valores recebidos e acrescentando metadados."
        )
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=DEFAULT_DATA_DIR,
        help="Diretório dos CSVs. Padrão: <raiz-do-projeto>/dados",
    )
    parser.add_argument(
        "--full-refresh",
        action="store_true",
        help=(
            "Esvazia a RAW e audit.processed_files antes de carregar "
            "novamente todos os arquivos."
        ),
    )
    parser.add_argument(
        "--recreate-tables",
        action="store_true",
        help=(
            "Apaga e recria as tabelas RAW e executa uma carga completa. "
            "Use quando a estrutura da RAW for alterada."
        ),
    )
    return parser.parse_args()


def required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Variável obrigatória ausente no .env: {name}")

    return value


def connect_database() -> Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=required_env("POSTGRES_DB"),
        user=required_env("POSTGRES_USER"),
        password=required_env("POSTGRES_PASSWORD"),
        application_name="engenharia_dados_raw_loader",
        autocommit=True,
    )


def split_sql_statements(script: str) -> list[str]:
    """
    Divide os arquivos DDL simples deste projeto.

    Os DDLs atuais não contêm funções, blocos DO ou strings com ponto
    e vírgula. Caso isso mude, use uma ferramenta de migração ou o psql.
    """
    return [
        statement.strip()
        for statement in script.split(";")
        if statement.strip()
    ]


def execute_ddl(connection: Connection) -> None:
    for ddl_file in DDL_FILES:
        if not ddl_file.exists():
            raise FileNotFoundError(
                f"Arquivo DDL não encontrado: {ddl_file}"
            )

        script = ddl_file.read_text(encoding="utf-8")

        with connection.transaction():
            for statement in split_sql_statements(script):
                connection.execute(statement)


def drop_raw_tables(connection: Connection) -> None:
    identifiers = sql.SQL(", ").join(
        sql.Identifier("raw", table)
        for table in RAW_TABLES
    )

    query = sql.SQL("DROP TABLE IF EXISTS {} CASCADE").format(
        identifiers
    )

    with connection.transaction():
        connection.execute(query)


def reset_raw_and_processed_files(connection: Connection) -> None:
    identifiers = sql.SQL(", ").join(
        sql.Identifier("raw", table)
        for table in RAW_TABLES
    )

    truncate_query = sql.SQL(
        "TRUNCATE TABLE {} RESTART IDENTITY"
    ).format(identifiers)

    with connection.transaction():
        connection.execute(truncate_query)
        connection.execute("DELETE FROM audit.processed_files")


def validate_raw_schema(connection: Connection) -> None:
    required_columns = {
        "raw_id",
        *AUDIT_COLUMNS,
    }

    for table in RAW_TABLES:
        rows = connection.execute(
            """
            SELECT column_name
            FROM information_schema.columns
            WHERE table_schema = 'raw'
              AND table_name = %s
            """,
            (table,),
        ).fetchall()

        current_columns = {row[0] for row in rows}
        missing = required_columns.difference(current_columns)

        if missing:
            missing_text = ", ".join(sorted(missing))
            raise RuntimeError(
                f"A tabela raw.{table} está no modelo antigo. "
                f"Colunas ausentes: {missing_text}. "
                "Execute novamente usando --recreate-tables."
            )


def discover_files(data_dir: Path) -> list[DiscoveredFile]:
    if not data_dir.exists():
        raise FileNotFoundError(
            f"Diretório de dados não encontrado: {data_dir}"
        )

    discovered: list[DiscoveredFile] = []

    for spec in FILE_SPECS:
        matches = sorted(
            path
            for path in data_dir.glob(spec.pattern)
            if path.is_file()
        )

        if spec.required and not matches:
            raise FileNotFoundError(
                f"Nenhum arquivo encontrado para o padrão: "
                f"{spec.pattern}"
            )

        discovered.extend(
            DiscoveredFile(path=path, spec=spec)
            for path in matches
        )

    return discovered


def calculate_file_hash(path: Path) -> str:
    digest = hashlib.sha256()

    with path.open("rb") as file:
        for block in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(block)

    return digest.hexdigest()


def calculate_row_hash(values: Sequence[str]) -> str:
    payload = json.dumps(
        list(values),
        ensure_ascii=False,
        separators=(",", ":"),
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def read_csv(
    path: Path,
    expected_columns: Sequence[str],
) -> pd.DataFrame:
    frame = pd.read_csv(
        path,
        dtype=str,
        encoding="utf-8-sig",
        keep_default_na=False,
        na_filter=False,
        on_bad_lines="error",
    )

    actual_columns = list(frame.columns)

    if actual_columns != list(expected_columns):
        raise ValueError(
            f"Cabeçalho inválido em {path.name}.\n"
            f"Esperado: {list(expected_columns)}\n"
            f"Recebido: {actual_columns}"
        )

    return frame


def build_rows(
    frame: pd.DataFrame,
    source_file: str,
    loaded_at: datetime,
    batch_id: UUID,
) -> Iterable[tuple[object, ...]]:
    for source_row_number, values in enumerate(
        frame.itertuples(index=False, name=None),
        start=2,
    ):
        source_values = tuple(
            "" if value is None else str(value)
            for value in values
        )
        row_hash = calculate_row_hash(source_values)

        yield (
            *source_values,
            source_file,
            source_row_number,
            loaded_at,
            batch_id,
            row_hash,
        )


def copy_rows(
    connection: Connection,
    table: str,
    source_columns: Sequence[str],
    rows: Iterable[tuple[object, ...]],
) -> None:
    columns = [*source_columns, *AUDIT_COLUMNS]

    query = sql.SQL("COPY {} ({}) FROM STDIN").format(
        sql.Identifier("raw", table),
        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
    )

    with connection.cursor() as cursor:
        with cursor.copy(query) as copy:
            for row in rows:
                copy.write_row(row)


def get_processed_file(
    connection: Connection,
    file_name: str,
) -> ProcessedFile | None:
    row = connection.execute(
        """
        SELECT
            file_hash,
            row_count,
            status
        FROM audit.processed_files
        WHERE file_name = %s
        """,
        (file_name,),
    ).fetchone()

    if row is None:
        return None

    return ProcessedFile(
        file_hash=str(row[0]),
        row_count=int(row[1]),
        status=str(row[2]),
    )


def mark_processed_file(
    connection: Connection,
    file_name: str,
    file_hash: str,
    row_count: int,
    status: str,
) -> None:
    connection.execute(
        """
        INSERT INTO audit.processed_files (
            file_name,
            file_hash,
            processed_at,
            row_count,
            status
        )
        VALUES (
            %s,
            %s,
            CURRENT_TIMESTAMP,
            %s,
            %s
        )
        ON CONFLICT (file_name)
        DO UPDATE SET
            file_hash = EXCLUDED.file_hash,
            processed_at = EXCLUDED.processed_at,
            row_count = EXCLUDED.row_count,
            status = EXCLUDED.status
        WHERE audit.processed_files.status <> 'SUCCESS'
           OR EXCLUDED.status = 'SUCCESS'
        """,
        (
            file_name,
            file_hash,
            row_count,
            status,
        ),
    )


def get_raw_file_names(connection: Connection) -> set[str]:
    unions = sql.SQL(" UNION ALL ").join(
        sql.SQL("SELECT source_file FROM {}").format(
            sql.Identifier("raw", table)
        )
        for table in RAW_TABLES
    )

    query = sql.SQL(
        "SELECT DISTINCT source_file FROM ({}) AS raw_files"
    ).format(unions)

    return {
        str(row[0])
        for row in connection.execute(query).fetchall()
    }


def get_successful_processed_file_names(
    connection: Connection,
) -> set[str]:
    return {
        str(row[0])
        for row in connection.execute(
            """
            SELECT file_name
            FROM audit.processed_files
            WHERE status = 'SUCCESS'
            """
        ).fetchall()
    }


def bootstrap_processed_files_if_needed(
    connection: Connection,
) -> None:
    processed_count = int(
        connection.execute(
            "SELECT COUNT(*) FROM audit.processed_files"
        ).fetchone()[0]
    )

    raw_file_names = get_raw_file_names(connection)

    if processed_count == 0 and raw_file_names:
        inserted_rows = connection.execute(
            """
            WITH latest_success AS (
                SELECT DISTINCT ON (source_file)
                    source_file,
                    file_hash,
                    COALESCE(finished_at, started_at) AS processed_at,
                    row_count
                FROM audit.loaded_files
                WHERE status = 'SUCCESS'
                ORDER BY
                    source_file,
                    COALESCE(finished_at, started_at) DESC
            )
            INSERT INTO audit.processed_files (
                file_name,
                file_hash,
                processed_at,
                row_count,
                status
            )
            SELECT
                source_file,
                file_hash,
                processed_at,
                row_count::INTEGER,
                'SUCCESS'
            FROM latest_success
            WHERE source_file = ANY(%s)
            ON CONFLICT (file_name) DO NOTHING
            RETURNING file_name
            """,
            (list(raw_file_names),),
        ).fetchall()

        if not inserted_rows:
            raise RuntimeError(
                "A RAW já possui dados, mas não foi possível reconstruir "
                "audit.processed_files a partir de audit.loaded_files. "
                "Execute --full-refresh para criar um estado idempotente."
            )

        print(
            "[MIGRAÇÃO] audit.processed_files preenchida com "
            f"{len(inserted_rows)} arquivos da Etapa 2."
        )

    raw_file_names = get_raw_file_names(connection)
    successful_files = get_successful_processed_file_names(connection)

    raw_without_control = raw_file_names.difference(successful_files)
    control_without_raw = successful_files.difference(raw_file_names)

    if raw_without_control:
        sample = ", ".join(sorted(raw_without_control)[:5])
        raise RuntimeError(
            "Existem arquivos na RAW sem controle idempotente em "
            f"audit.processed_files. Exemplos: {sample}. "
            "Execute --full-refresh."
        )

    if control_without_raw:
        sample = ", ".join(sorted(control_without_raw)[:5])
        raise RuntimeError(
            "Existem arquivos marcados como processados sem linhas na RAW. "
            f"Exemplos: {sample}. Execute --full-refresh."
        )


def create_batch(
    connection: Connection,
    batch_id: UUID,
    total_files: int,
) -> None:
    connection.execute(
        """
        INSERT INTO audit.load_batches (
            batch_id,
            status,
            total_files
        )
        VALUES (%s, 'RUNNING', %s)
        """,
        (batch_id, total_files),
    )


def create_file_audit(
    connection: Connection,
    batch_id: UUID,
    source_file: str,
    target_table: str,
    file_hash: str,
    file_size_bytes: int,
    file_modified_at: datetime,
    status: str,
) -> int:
    row = connection.execute(
        """
        INSERT INTO audit.loaded_files (
            batch_id,
            source_file,
            target_table,
            file_hash,
            file_size_bytes,
            file_modified_at,
            status,
            finished_at
        )
        VALUES (
            %s, %s, %s, %s, %s, %s, %s,
            CASE
                WHEN %s IN ('SKIPPED', 'FAILED')
                    THEN CURRENT_TIMESTAMP
                ELSE NULL
            END
        )
        RETURNING file_load_id
        """,
        (
            batch_id,
            source_file,
            target_table,
            file_hash,
            file_size_bytes,
            file_modified_at,
            status,
            status,
        ),
    ).fetchone()

    return int(row[0])


def finish_file_audit(
    connection: Connection,
    file_load_id: int,
    status: str,
    row_count: int,
    error_message: str | None = None,
) -> None:
    connection.execute(
        """
        UPDATE audit.loaded_files
        SET status = %s,
            row_count = %s,
            error_message = %s,
            finished_at = CURRENT_TIMESTAMP
        WHERE file_load_id = %s
        """,
        (
            status,
            row_count,
            error_message,
            file_load_id,
        ),
    )


def finish_batch(
    connection: Connection,
    batch_id: UUID,
    status: str,
    loaded_files: int,
    skipped_files: int,
    failed_files: int,
    total_rows: int,
    error_message: str | None,
) -> None:
    connection.execute(
        """
        UPDATE audit.load_batches
        SET status = %s,
            loaded_files = %s,
            skipped_files = %s,
            failed_files = %s,
            total_rows = %s,
            error_message = %s,
            finished_at = CURRENT_TIMESTAMP
        WHERE batch_id = %s
        """,
        (
            status,
            loaded_files,
            skipped_files,
            failed_files,
            total_rows,
            error_message,
            batch_id,
        ),
    )


def main() -> int:
    arguments = parse_arguments()
    data_dir = arguments.data_dir.resolve()

    load_dotenv(PROJECT_ROOT / ".env")

    batch_id = uuid4()
    loaded_files = 0
    skipped_files = 0
    failed_files = 0
    total_rows = 0
    errors: list[str] = []

    try:
        with connect_database() as connection:
            if arguments.recreate_tables:
                drop_raw_tables(connection)

            execute_ddl(connection)
            validate_raw_schema(connection)

            if arguments.full_refresh or arguments.recreate_tables:
                reset_raw_and_processed_files(connection)
            else:
                bootstrap_processed_files_if_needed(connection)

            discovered_files = discover_files(data_dir)

            create_batch(
                connection=connection,
                batch_id=batch_id,
                total_files=len(discovered_files),
            )

            print("=" * 72)
            print("CARGA IDEMPOTENTE DA CAMADA RAW")
            print("=" * 72)
            print(f"Batch ID: {batch_id}")
            print(f"Diretório: {data_dir}")
            print(f"Arquivos encontrados: {len(discovered_files)}")
            print()

            for discovered in discovered_files:
                path = discovered.path
                spec = discovered.spec
                source_file = path.relative_to(data_dir).as_posix()
                file_hash = calculate_file_hash(path)
                file_stat = path.stat()
                file_modified_at = datetime.fromtimestamp(
                    file_stat.st_mtime,
                    tz=timezone.utc,
                )

                processed = get_processed_file(
                    connection,
                    source_file,
                )

                if (
                    processed is not None
                    and processed.status == "SUCCESS"
                    and processed.file_hash == file_hash
                ):
                    create_file_audit(
                        connection=connection,
                        batch_id=batch_id,
                        source_file=source_file,
                        target_table=f"raw.{spec.table}",
                        file_hash=file_hash,
                        file_size_bytes=file_stat.st_size,
                        file_modified_at=file_modified_at,
                        status="SKIPPED",
                    )
                    skipped_files += 1
                    print(f"[IGNORADO] {source_file}")
                    continue

                if (
                    processed is not None
                    and processed.status == "SUCCESS"
                    and processed.file_hash != file_hash
                ):
                    message = (
                        f"{source_file}: o arquivo já foi processado, mas "
                        "seu conteúdo mudou. Para substituir toda a massa, "
                        "execute o carregador com --full-refresh."
                    )
                    file_load_id = create_file_audit(
                        connection=connection,
                        batch_id=batch_id,
                        source_file=source_file,
                        target_table=f"raw.{spec.table}",
                        file_hash=file_hash,
                        file_size_bytes=file_stat.st_size,
                        file_modified_at=file_modified_at,
                        status="RUNNING",
                    )
                    finish_file_audit(
                        connection=connection,
                        file_load_id=file_load_id,
                        status="FAILED",
                        row_count=0,
                        error_message=message,
                    )
                    failed_files += 1
                    errors.append(message)
                    print(f"[BLOQUEADO] {message}", file=sys.stderr)
                    continue

                file_load_id = create_file_audit(
                    connection=connection,
                    batch_id=batch_id,
                    source_file=source_file,
                    target_table=f"raw.{spec.table}",
                    file_hash=file_hash,
                    file_size_bytes=file_stat.st_size,
                    file_modified_at=file_modified_at,
                    status="RUNNING",
                )

                mark_processed_file(
                    connection=connection,
                    file_name=source_file,
                    file_hash=file_hash,
                    row_count=0,
                    status="PROCESSING",
                )

                try:
                    frame = read_csv(path, spec.columns)
                    loaded_at = datetime.now(timezone.utc)

                    with connection.transaction():
                        copy_rows(
                            connection=connection,
                            table=spec.table,
                            source_columns=spec.columns,
                            rows=build_rows(
                                frame=frame,
                                source_file=source_file,
                                loaded_at=loaded_at,
                                batch_id=batch_id,
                            ),
                        )
                        finish_file_audit(
                            connection=connection,
                            file_load_id=file_load_id,
                            status="SUCCESS",
                            row_count=len(frame),
                        )
                        mark_processed_file(
                            connection=connection,
                            file_name=source_file,
                            file_hash=file_hash,
                            row_count=len(frame),
                            status="SUCCESS",
                        )

                    loaded_files += 1
                    total_rows += len(frame)
                    print(
                        f"[CARREGADO] {source_file} "
                        f"-> raw.{spec.table} ({len(frame)} linhas)"
                    )

                except Exception as error:
                    message = f"{source_file}: {error}"
                    errors.append(message)
                    failed_files += 1

                    finish_file_audit(
                        connection=connection,
                        file_load_id=file_load_id,
                        status="FAILED",
                        row_count=0,
                        error_message=str(error),
                    )
                    mark_processed_file(
                        connection=connection,
                        file_name=source_file,
                        file_hash=file_hash,
                        row_count=0,
                        status="FAILED",
                    )
                    print(f"[FALHA] {message}", file=sys.stderr)

            if failed_files == 0:
                batch_status = "SUCCESS"
            elif loaded_files > 0 or skipped_files > 0:
                batch_status = "PARTIAL"
            else:
                batch_status = "FAILED"

            finish_batch(
                connection=connection,
                batch_id=batch_id,
                status=batch_status,
                loaded_files=loaded_files,
                skipped_files=skipped_files,
                failed_files=failed_files,
                total_rows=total_rows,
                error_message="\n".join(errors) if errors else None,
            )

            print()
            print("=" * 72)
            print("RESUMO")
            print("=" * 72)
            print(f"Batch ID: {batch_id}")
            print(f"Status: {batch_status}")
            print(f"Arquivos carregados: {loaded_files}")
            print(f"Arquivos ignorados: {skipped_files}")
            print(f"Arquivos com falha: {failed_files}")
            print(f"Linhas carregadas: {total_rows}")
            print("=" * 72)

            return 0 if failed_files == 0 else 1

    except Exception as error:
        print(
            f"Falha geral na carga RAW: {error}",
            file=sys.stderr,
        )

        try:
            with connect_database() as connection:
                existing_batch = connection.execute(
                    """
                    SELECT EXISTS (
                        SELECT 1
                        FROM audit.load_batches
                        WHERE batch_id = %s
                    )
                    """,
                    (batch_id,),
                ).fetchone()

                if existing_batch and existing_batch[0]:
                    finish_batch(
                        connection=connection,
                        batch_id=batch_id,
                        status="FAILED",
                        loaded_files=loaded_files,
                        skipped_files=skipped_files,
                        failed_files=max(1, failed_files),
                        total_rows=total_rows,
                        error_message=str(error),
                    )
        except Exception:
            pass

        return 1


if __name__ == "__main__":
    raise SystemExit(main())