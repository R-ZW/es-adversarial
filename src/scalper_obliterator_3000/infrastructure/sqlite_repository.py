"""Persistência da bilheteria em SQLite."""

import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from ..domain.models import (
    Account,
    CatalogEntry,
    Event,
    Order,
    OrderRequest,
    OrderStatus,
    RefusalReason,
    SaleSession,
    Ticket,
)
from ..domain.policies import evaluate_order


class SQLiteTicketingRepository:
    """Repositório da bilheteria em um banco SQLite local."""

    def __init__(self, database_path: Path) -> None:
        """Receba o caminho do arquivo do banco de dados."""
        self.database_path = database_path

    def initialize(self) -> None:
        """Crie o diretório e aplique o esquema ao banco local."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        schema_path = Path(__file__).with_name("schema.sql")
        schema = schema_path.read_text(encoding="utf-8")
        with closing(self._connect()) as connection, connection:
            connection.executescript(schema)
            _backfill_tickets(connection)

    def _connect(self) -> sqlite3.Connection:
        """Abra uma conexão com chaves estrangeiras habilitadas."""
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def add_account(self, account: Account) -> None:
        """Grave uma conta ou informe que o usuário já existe."""
        with closing(self._connect()) as connection, connection:
            insertion = connection.execute(
                """
                INSERT INTO accounts (id, display_name, username)
                VALUES (?, ?, ?)
                ON CONFLICT (username) DO NOTHING
                """,
                (account.id, account.display_name, account.username),
            )
            if insertion.rowcount == 0:
                raise ValueError("Esse nome de usuário já está em uso.")

    def list_accounts(self) -> list[Account]:
        """Liste as contas ordenadas pelo nome de usuário."""
        with closing(self._connect()) as connection:
            account_rows = connection.execute(
                """
                SELECT id, display_name, username
                FROM accounts
                ORDER BY username
                """
            ).fetchall()
        return [Account(**dict(account_row)) for account_row in account_rows]

    def add_event(self, event: Event) -> None:
        """Grave um evento em uma transação."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO events (
                    id, name, starts_at, price_cents, capacity, account_limit
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    event.id,
                    event.name,
                    event.starts_at.isoformat(),
                    event.price_cents,
                    event.capacity,
                    event.account_limit,
                ),
            )

    def list_events(self) -> list[CatalogEntry]:
        """Liste eventos por data e inclua aqueles com venda fechada."""
        with closing(self._connect()) as connection:
            catalog_rows = connection.execute(
                """
                SELECT events.*, sale_sessions.id AS sale_id, initial_capacity,
                       available_quantity,
                       sale_sessions.account_limit AS sale_limit
                FROM events
                LEFT JOIN sale_sessions ON sale_sessions.event_id = events.id
                ORDER BY starts_at, name, events.id
                """
            ).fetchall()

        catalog_entries: list[CatalogEntry] = []
        for catalog_row in catalog_rows:
            event = Event(
                id=catalog_row["id"],
                name=catalog_row["name"],
                starts_at=datetime.fromisoformat(catalog_row["starts_at"]),
                price_cents=catalog_row["price_cents"],
                capacity=catalog_row["capacity"],
                account_limit=catalog_row["account_limit"],
            )
            sale = None
            if catalog_row["sale_id"] is not None:
                sale = SaleSession(
                    id=catalog_row["sale_id"],
                    event_id=event.id,
                    initial_capacity=catalog_row["initial_capacity"],
                    available_quantity=catalog_row["available_quantity"],
                    account_limit=catalog_row["sale_limit"],
                )
            catalog_entries.append(CatalogEntry(event=event, sale=sale))
        return catalog_entries

    def open_manual_sale(self, event_id: str, sale_id: str) -> SaleSession:
        """Abra uma venda ou devolva a sessão existente."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO sale_sessions (
                    id, event_id, initial_capacity, available_quantity,
                    account_limit
                )
                SELECT ?, id, capacity, capacity, account_limit
                FROM events
                WHERE id = ?
                ON CONFLICT (event_id) DO NOTHING
                """,
                (sale_id, event_id),
            )
            sale_row = connection.execute(
                """
                SELECT id, event_id, initial_capacity, available_quantity,
                       account_limit
                FROM sale_sessions WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()
            if sale_row is None:
                raise ValueError("Evento não encontrado.")
            return SaleSession(**dict(sale_row))

    def process_order(
        self,
        request: OrderRequest,
        created_at: datetime,
    ) -> Order:
        """Leia a cota e o estoque sob a mesma trava da compra."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            existing_row = connection.execute(
                "SELECT * FROM orders WHERE id = ?",
                (request.id,),
            ).fetchone()
            if existing_row is not None:
                existing_order = _order_from_row(existing_row)
                if existing_order.request != request:
                    raise ValueError(
                        "O identificador já pertence a outro pedido."
                    )
                return existing_order

            sale_row = connection.execute(
                """
                SELECT events.price_cents, sale_sessions.account_limit,
                       sale_sessions.available_quantity,
                       (SELECT COALESCE(SUM(quantity), 0)
                        FROM orders
                        WHERE sale_id = sale_sessions.id
                          AND account_id = accounts.id
                          AND status = 'confirmed') AS purchased_quantity
                FROM sale_sessions
                JOIN events ON events.id = sale_sessions.event_id
                JOIN accounts ON accounts.id = ?
                WHERE sale_sessions.id = ?
                """,
                (request.account_id, request.sale_id),
            ).fetchone()
            if sale_row is None:
                raise ValueError("Conta ou venda indisponível.")

            refusal_reason = evaluate_order(
                requested_quantity=request.quantity,
                purchased_quantity=sale_row["purchased_quantity"],
                account_limit=sale_row["account_limit"],
                available_quantity=sale_row["available_quantity"],
            )
            if refusal_reason is None:
                status = OrderStatus.CONFIRMED
                connection.execute(
                    """
                    UPDATE sale_sessions
                    SET available_quantity = available_quantity - ?
                    WHERE id = ?
                    """,
                    (request.quantity, request.sale_id),
                )
            else:
                status = OrderStatus.REFUSED

            order = Order(
                request=request,
                unit_price_cents=sale_row["price_cents"],
                status=status,
                refusal_reason=refusal_reason,
                created_at=created_at,
            )
            connection.execute(
                """
                INSERT INTO orders (
                    id, account_id, sale_id, quantity, unit_price_cents,
                    status, refusal_reason, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    request.id,
                    request.account_id,
                    request.sale_id,
                    request.quantity,
                    order.unit_price_cents,
                    order.status,
                    order.refusal_reason,
                    order.created_at.isoformat(),
                ),
            )
            if order.status is OrderStatus.CONFIRMED:
                _issue_tickets(connection, request)
            return order

    def list_orders(self, account_id: str) -> list[Order]:
        """Liste as tentativas da conta por data decrescente."""
        with closing(self._connect()) as connection:
            order_rows = connection.execute(
                """
                SELECT * FROM orders
                WHERE account_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (account_id,),
            ).fetchall()
        return [_order_from_row(order_row) for order_row in order_rows]

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Consulte os ingressos pelo titular atual."""
        with closing(self._connect()) as connection:
            ticket_rows = connection.execute(
                """
                SELECT tickets.id, tickets.order_id, tickets.holder_account_id,
                       tickets.unit_number, sale_sessions.event_id
                FROM tickets
                JOIN orders ON orders.id = tickets.order_id
                JOIN sale_sessions ON sale_sessions.id = orders.sale_id
                WHERE tickets.holder_account_id = ?
                ORDER BY orders.created_at DESC, orders.id, tickets.unit_number
                """,
                (holder_account_id,),
            ).fetchall()
        return [Ticket(**dict(ticket_row)) for ticket_row in ticket_rows]


def _backfill_tickets(connection: sqlite3.Connection) -> None:
    """Emita ingressos dos pedidos confirmados antes desta etapa."""
    if connection.execute("PRAGMA user_version").fetchone()[0] >= 1:
        return

    connection.execute("BEGIN IMMEDIATE")
    if connection.execute("PRAGMA user_version").fetchone()[0] >= 1:
        return

    requests = connection.execute(
        """
        SELECT id, account_id, sale_id, quantity
        FROM orders
        WHERE status = 'confirmed'
        """
    ).fetchall()
    for request_row in requests:
        _issue_tickets(connection, OrderRequest(**dict(request_row)))
    connection.execute("PRAGMA user_version = 1")


def _issue_tickets(
    connection: sqlite3.Connection,
    request: OrderRequest,
) -> None:
    """Grave um ingresso por unidade na transação do pedido."""
    connection.executemany(
        """
        INSERT INTO tickets (id, order_id, holder_account_id, unit_number)
        VALUES (?, ?, ?, ?)
        """,
        (
            (uuid4().hex, request.id, request.account_id, unit_number)
            for unit_number in range(1, request.quantity + 1)
        ),
    )


def _order_from_row(order_row: sqlite3.Row) -> Order:
    """Reconstrua a solicitação e seu desfecho a partir da linha."""
    refusal_reason = order_row["refusal_reason"]
    return Order(
        request=OrderRequest(
            id=order_row["id"],
            account_id=order_row["account_id"],
            sale_id=order_row["sale_id"],
            quantity=order_row["quantity"],
        ),
        unit_price_cents=order_row["unit_price_cents"],
        status=OrderStatus(order_row["status"]),
        refusal_reason=(
            RefusalReason(refusal_reason) if refusal_reason else None
        ),
        created_at=datetime.fromisoformat(order_row["created_at"]),
    )
