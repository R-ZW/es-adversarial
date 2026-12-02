"""Migração de pedidos para o fluxo de revisão por rede."""

import sqlite3
from pathlib import Path


def migrate_network_review(connection: sqlite3.Connection) -> None:
    """Atualize o esquema e preserve os pedidos e seus ingressos."""
    if connection.execute("PRAGMA user_version").fetchone()[0] >= 2:
        return

    connection.execute("PRAGMA foreign_keys = OFF")
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            if connection.execute("PRAGMA user_version").fetchone()[0] >= 2:
                return

            migration_path = Path(__file__).with_name("002_network_review.sql")
            statement = ""
            for line in migration_path.read_text("utf-8").splitlines(True):
                statement += line
                if sqlite3.complete_statement(statement):
                    connection.execute(statement)
                    statement = ""
            if statement.strip():
                raise RuntimeError("A migração de revisão está incompleta.")
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError(
                    "A migração de revisão tem vínculos inválidos."
                )
            connection.execute("PRAGMA user_version = 2")
    finally:
        connection.execute("PRAGMA foreign_keys = ON")
