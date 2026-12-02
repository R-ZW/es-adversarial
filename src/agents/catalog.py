"""Leitura dos eventos usados para preparar ou consultar uma simulação."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from scalper_obliterator_3000.domain.models import Event


def read_catalog(database_path: Path) -> list[Event]:
    """Consulte apenas o cadastro do evento, sem atualizar a venda."""
    if not database_path.is_file():
        raise ValueError("Carregue os exemplos na bilheteria em modo demo.")
    uri = database_path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        rows = connection.execute(
            """
            SELECT id, name, starts_at, price_cents, capacity, account_limit
            FROM events ORDER BY starts_at, name, id
            """
        ).fetchall()
    return [
        Event(event_id, name, datetime.fromisoformat(starts_at), price,
              capacity, account_limit)
        for event_id, name, starts_at, price, capacity, account_limit in rows
    ]
