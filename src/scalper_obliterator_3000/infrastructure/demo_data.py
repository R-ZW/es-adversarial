"""Carga opcional dos dados fictícios da bilheteria."""

from datetime import datetime, time, timedelta
from sqlite3 import Connection, IntegrityError
from uuid import NAMESPACE_URL, uuid5


DEMO_BUYERS = (
    ("Ana", "demo-ana"),
    ("Bruno", "demo-bruno"),
    ("Lia", "demo-lia"),
    ("Noel", "demo-noel"),
)
DEMO_SALES = (
    ("d2", "Festival de Rua · Demo D2", False),
    ("d3", "Festival de Rua · Demo D3", True),
)


def insert_demo_data(connection: Connection, reference: datetime) -> bool:
    """Insira os exemplos que faltam dentro da transação da carga."""
    event_date = reference.astimezone().date() + timedelta(days=1)
    starts_at = datetime.combine(event_date, time(19)).isoformat()
    previous_changes = connection.total_changes

    for display_name, username in DEMO_BUYERS:
        try:
            connection.execute(
                """
                INSERT INTO accounts (id, display_name, username)
                VALUES (?, ?, ?)
                ON CONFLICT (id) DO NOTHING
                """,
                (_demo_id(f"account/{username}"), display_name, username),
            )
        except IntegrityError as error:
            if error.sqlite_errorname != "SQLITE_CONSTRAINT_UNIQUE":
                raise
            raise ValueError(
                f"O nome @{username} já está em uso neste banco."
            ) from error

    for scenario, name, holder_verification in DEMO_SALES:
        event_id = _demo_id(f"event/{scenario}")
        connection.execute(
            """
            INSERT INTO events (
                id, name, starts_at, price_cents, capacity, account_limit
            )
            VALUES (?, ?, ?, 2500, 16, 4)
            ON CONFLICT (id) DO NOTHING
            """,
            (event_id, name, starts_at),
        )
        connection.execute(
            """
            INSERT INTO sale_sessions (
                id, event_id, initial_capacity, available_quantity,
                account_limit, network_review_enabled,
                holder_verification_required
            )
            SELECT ?, id, capacity, capacity, account_limit, 1, ?
            FROM events
            WHERE id = ?
            ON CONFLICT (event_id) DO NOTHING
            """,
            (_demo_id(f"sale/{scenario}"), holder_verification, event_id),
        )

    return connection.total_changes > previous_changes


def _demo_id(resource: str) -> str:
    """Gere um identificador estável para reaplicar a carga."""
    return uuid5(
        NAMESPACE_URL, f"scalper-obliterator-3000/demo/{resource}",
    ).hex
