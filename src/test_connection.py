from __future__ import annotations

import os
import sys

import psycopg
from dotenv import load_dotenv


def required_env(name: str) -> str:
    value = os.getenv(name)

    if not value:
        raise RuntimeError(f"Variável obrigatória ausente: {name}")

    return value


def main() -> int:
    load_dotenv()

    try:
        with psycopg.connect(
            host=os.getenv("POSTGRES_HOST", "localhost"),
            port=int(os.getenv("POSTGRES_PORT", "5432")),
            dbname=required_env("POSTGRES_DB"),
            user=required_env("POSTGRES_USER"),
            password=required_env("POSTGRES_PASSWORD"),
        ) as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    """
                    SELECT
                        current_database(),
                        current_user
                    """
                )

                database, user = cursor.fetchone()

                cursor.execute(
                    """
                    SELECT schema_name
                    FROM information_schema.schemata
                    WHERE schema_name IN (
                        'raw',
                        'staging',
                        'mart',
                        'audit'
                    )
                    ORDER BY schema_name
                    """
                )

                schemas = [row[0] for row in cursor.fetchall()]

        print(f"Banco: {database}")
        print(f"Usuário: {user}")
        print(f"Schemas: {', '.join(schemas)}")

        expected = {"raw", "staging", "mart", "audit"}
        missing = expected.difference(schemas)

        if missing:
            print(f"Schemas ausentes: {', '.join(sorted(missing))}")
            return 1

        print("Conexão e schemas validados com sucesso.")
        return 0

    except Exception as error:
        print(f"Falha na validação: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())