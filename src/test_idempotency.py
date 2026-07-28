from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from psycopg import sql


PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOADER_PATH = PROJECT_ROOT / "src" / "load_raw.py"

RAW_TABLES = [
    "clientes",
    "produtos",
    "vendedores",
    "pedidos",
    "itens_pedido",
    "pagamentos",
    "estoque",
]


def required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Variável obrigatória ausente: {name}")

    return value


def connect_database() -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        dbname=required_env("POSTGRES_DB"),
        user=required_env("POSTGRES_USER"),
        password=required_env("POSTGRES_PASSWORD"),
        application_name="engenharia_dados_idempotency_test",
    )


def count_raw_rows(
    connection: psycopg.Connection,
) -> dict[str, int]:
    counts: dict[str, int] = {}

    for table in RAW_TABLES:
        query = sql.SQL("SELECT COUNT(*) FROM {}").format(
            sql.Identifier("raw", table)
        )
        counts[table] = int(connection.execute(query).fetchone()[0])

    return counts


def run_loader() -> None:
    subprocess.run(
        [sys.executable, str(LOADER_PATH)],
        cwd=PROJECT_ROOT,
        check=True,
    )


def get_latest_batch(
    connection: psycopg.Connection,
) -> tuple[str, int, int, int, int, int]:
    row = connection.execute(
        """
        SELECT
            status,
            total_files,
            loaded_files,
            skipped_files,
            failed_files,
            total_rows
        FROM audit.load_batches
        ORDER BY started_at DESC
        LIMIT 1
        """
    ).fetchone()

    if row is None:
        raise RuntimeError("Nenhum lote foi encontrado.")

    return (
        str(row[0]),
        int(row[1]),
        int(row[2]),
        int(row[3]),
        int(row[4]),
        int(row[5]),
    )


def main() -> int:
    load_dotenv(PROJECT_ROOT / ".env")

    print("=" * 72)
    print("TESTE OBRIGATÓRIO DE IDEMPOTÊNCIA")
    print("=" * 72)

    print("Executando a primeira carga...")
    run_loader()

    with connect_database() as connection:
        after_first = count_raw_rows(connection)

    print("Executando novamente sem alterar os arquivos...")
    run_loader()

    with connect_database() as connection:
        after_second = count_raw_rows(connection)
        latest_batch = get_latest_batch(connection)

    print()
    print("Contagens após a primeira execução:")
    print(after_first)
    print("Contagens após a segunda execução:")
    print(after_second)
    print()

    if after_first != after_second:
        print(
            "FALHA: a segunda execução alterou a quantidade de linhas.",
            file=sys.stderr,
        )
        return 1

    (
        status,
        total_files,
        loaded_files,
        skipped_files,
        failed_files,
        total_rows,
    ) = latest_batch

    if status != "SUCCESS":
        print(
            f"FALHA: o último lote terminou com status {status}.",
            file=sys.stderr,
        )
        return 1

    if failed_files != 0:
        print(
            "FALHA: houve arquivos com erro na segunda execução.",
            file=sys.stderr,
        )
        return 1

    if loaded_files != 0 or total_rows != 0:
        print(
            "FALHA: a segunda execução carregou linhas novas.",
            file=sys.stderr,
        )
        return 1

    if skipped_files != total_files:
        print(
            "FALHA: nem todos os arquivos foram ignorados.",
            file=sys.stderr,
        )
        return 1

    print("Último lote:")
    print(
        {
            "status": status,
            "total_files": total_files,
            "loaded_files": loaded_files,
            "skipped_files": skipped_files,
            "failed_files": failed_files,
            "total_rows": total_rows,
        }
    )
    print()
    print("SUCESSO: a carga é idempotente.")
    print("A segunda execução não aumentou nenhuma tabela RAW.")
    print("=" * 72)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())