"""Migrações do esquema da bilheteria."""

import sqlite3
from pathlib import Path


def migrate_database(connection: sqlite3.Connection) -> None:
    """Aplique as migrações posteriores à emissão de ingressos."""
    _apply_migration(connection, 2, "002_network_review.sql")
    _apply_migration(connection, 3, "003_holder_verification.sql")
    _apply_migration(connection, 4, "004_nominal_transfers.sql")
    _apply_migration(connection, 5, "005_ticket_admissions.sql")
    _apply_migration(connection, 6, "006_web_access.sql")
    _apply_migration(connection, 7, "007_checkout_drafts.sql")
    _apply_migration(connection, 8, "008_checkout_network.sql")
    _apply_migration(connection, 9, "009_holder_verification_web.sql")
    _apply_migration(connection, 10, "010_transfer_drafts.sql")


def _apply_migration(
    connection: sqlite3.Connection,
    version: int,
    filename: str,
) -> None:
    """Atualize o esquema e preserve os vínculos existentes."""
    if connection.execute("PRAGMA user_version").fetchone()[0] >= version:
        return

    connection.execute("PRAGMA foreign_keys = OFF")
    try:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            current_version = connection.execute(
                "PRAGMA user_version"
            ).fetchone()[0]
            if current_version >= version:
                return

            migration_path = Path(__file__).with_name(filename)
            statement = ""
            for line in migration_path.read_text("utf-8").splitlines(True):
                statement += line
                if sqlite3.complete_statement(statement):
                    connection.execute(statement)
                    statement = ""
            if statement.strip():
                raise RuntimeError("A migração está incompleta.")
            if connection.execute("PRAGMA foreign_key_check").fetchone():
                raise RuntimeError(
                    "A migração tem vínculos inválidos."
                )
            connection.execute(f"PRAGMA user_version = {version}")
    finally:
        connection.execute("PRAGMA foreign_keys = ON")
