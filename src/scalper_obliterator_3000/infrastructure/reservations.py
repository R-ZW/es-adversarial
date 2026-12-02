"""Operações de reserva e devolução ao estoque."""

import sqlite3
from datetime import datetime


def change_stock(
    connection: sqlite3.Connection, sale_id: str, delta: int,
) -> None:
    """Aplique a variação ao saldo na transação corrente."""
    connection.execute(
        """
        UPDATE sale_sessions SET available_quantity = available_quantity + ?
        WHERE id = ?
        """,
        (delta, sale_id),
    )


def expire_reservations(
    connection: sqlite3.Connection, now: datetime,
) -> None:
    """Encerre as reservas vencidas e devolva suas unidades ao saldo."""
    expired_orders = connection.execute(
        """
        UPDATE orders
        SET status = 'refused', refusal_reason = 'reservation_expired'
        WHERE status = 'awaiting_verification' AND reservation_expires_at <= ?
        RETURNING sale_id, quantity
        """,
        (now.isoformat(),),
    ).fetchall()
    for expired_order in expired_orders:
        change_stock(
            connection, expired_order["sale_id"], expired_order["quantity"],
        )


def refresh_reservations(
    connection: sqlite3.Connection, now: datetime,
) -> None:
    """Libere reservas vencidas antes de uma consulta de estoque."""
    due = connection.execute(
        """
        SELECT 1 FROM orders
        WHERE status = 'awaiting_verification' AND reservation_expires_at <= ?
        LIMIT 1
        """,
        (now.isoformat(),),
    ).fetchone()
    if due is not None:
        with connection:
            connection.execute("BEGIN IMMEDIATE")
            expire_reservations(connection, now)
