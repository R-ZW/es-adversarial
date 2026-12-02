"""Persistência da bilheteria em SQLite."""

import sqlite3
from collections.abc import Callable
from contextlib import closing
from datetime import datetime
from pathlib import Path
from uuid import uuid4

from ..domain.admissions import Admission, TicketPresentation
from ..domain.holder_documents import ADMINISTRATIVE_HOLDER_PREFIX
from ..domain.models import (
    Account,
    AdministrativeVerification,
    CatalogEntry,
    CheckoutControls,
    Event,
    Order,
    OrderRequest,
    OrderStatus,
    RefusalReason,
    ReviewDecision,
    ReviewDetails,
    SaleSession,
    Ticket,
    TicketTransfer,
    TransferRequest,
    VerificationMethod,
)
from ..domain.policies import (
    NETWORK_REVIEW_WINDOW,
    VERIFICATION_RESERVATION_DURATION,
    evaluate_order,
    utc_now,
)
from .admissions import (
    initialize_signing_key,
    read_ticket_presentation,
    record_admission,
)
from .demo_data import insert_demo_data
from .holder_verification import (
    administrative_holder_code,
    record_verification,
    require_administrator,
)
from .migrations import migrate_database
from .reservations import (
    change_stock,
    expire_reservations,
    refresh_reservations,
)
from .ticket_transfers import apply_ticket_transfer, transfer_from_row


class SQLiteTicketingRepository:
    """Repositório da bilheteria em um banco SQLite local."""

    def __init__(
        self,
        database_path: Path,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Receba o caminho do arquivo do banco de dados."""
        self.database_path = database_path
        self.clock = clock

    def initialize(self) -> None:
        """Crie o diretório e aplique o esquema ao banco local."""
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        schema_path = Path(__file__).with_name("schema.sql")
        schema = schema_path.read_text(encoding="utf-8")
        with closing(self._connect()) as connection:
            connection.executescript(schema)
            with connection:
                _backfill_tickets(connection)
            migrate_database(connection)
            initialize_signing_key(connection)

    def load_demo_data(self) -> bool:
        """Carregue os dados fictícios em uma única transação."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            return insert_demo_data(connection, self.clock())

    def _connect(self) -> sqlite3.Connection:
        """Abra uma conexão com chaves estrangeiras habilitadas."""
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def add_account(self, account: Account) -> None:
        """Grave uma conta ou informe que o usuário já existe."""
        with closing(self._connect()) as connection, connection:
            insert_account(connection, account)

    def list_accounts(self) -> list[Account]:
        """Liste as contas ordenadas pelo nome de usuário."""
        with closing(self._connect()) as connection:
            account_rows = connection.execute(
                """
                SELECT id, display_name, username
                FROM accounts
                WHERE NOT EXISTS (
                    SELECT 1 FROM web_credentials
                    WHERE account_id = accounts.id AND role = 'admin'
                )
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
            refresh_reservations(connection, self.clock())
            catalog_rows = connection.execute(
                """
                SELECT events.*, sale_balances.id AS sale_id, initial_capacity,
                       available_quantity,
                       sale_balances.account_limit AS sale_limit,
                       network_review_enabled, holder_verification_required,
                       reserved_quantity, verification_count,
                       nominal_tickets_enabled
                FROM events
                LEFT JOIN sale_balances ON sale_balances.event_id = events.id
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
                    network_review_enabled=bool(
                        catalog_row["network_review_enabled"]
                    ),
                    holder_verification_required=bool(
                        catalog_row["holder_verification_required"]
                    ),
                    reserved_quantity=catalog_row["reserved_quantity"],
                    verification_count=catalog_row["verification_count"],
                    nominal_tickets_enabled=bool(
                        catalog_row["nominal_tickets_enabled"]
                    ),
                )
            catalog_entries.append(CatalogEntry(event=event, sale=sale))
        return catalog_entries

    def open_manual_sale(self, event_id: str, sale_id: str) -> SaleSession:
        """Abra uma venda ou devolva a sessão existente."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            expire_reservations(connection, self.clock())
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
                SELECT * FROM sale_balances WHERE event_id = ?
                """,
                (event_id,),
            ).fetchone()
            if sale_row is None:
                raise ValueError("Evento não encontrado.")
            sale = dict(sale_row)
            sale["network_review_enabled"] = bool(
                sale["network_review_enabled"]
            )
            sale["holder_verification_required"] = bool(
                sale["holder_verification_required"]
            )
            sale["nominal_tickets_enabled"] = bool(
                sale["nominal_tickets_enabled"]
            )
            return SaleSession(**sale)

    def set_network_review(self, sale_id: str, enabled: bool) -> None:
        """Configure o controle para novas tentativas da venda."""
        with closing(self._connect()) as connection, connection:
            update = connection.execute(
                """
                UPDATE sale_sessions SET network_review_enabled = ?
                WHERE id = ?
                """,
                (enabled, sale_id),
            )
            if update.rowcount == 0:
                raise ValueError("Venda não encontrada.")

    def set_holder_verification(self, sale_id: str, required: bool) -> None:
        """Configure a exigência para as próximas compras da venda."""
        with closing(self._connect()) as connection, connection:
            update = connection.execute(
                """
                UPDATE sale_sessions
                SET holder_verification_required = ?,
                    nominal_tickets_enabled = CASE
                        WHEN ? THEN nominal_tickets_enabled ELSE 0
                    END
                WHERE id = ?
                """,
                (required, required, sale_id),
            )
            if update.rowcount == 0:
                raise ValueError("Venda não encontrada.")

    def set_nominal_tickets(self, sale_id: str, enabled: bool) -> None:
        """Altere D4 respeitando a exigência de verificação."""
        with closing(self._connect()) as connection, connection:
            update = connection.execute(
                """
                UPDATE sale_sessions SET nominal_tickets_enabled = ?
                WHERE id = ? AND (? = 0 OR holder_verification_required = 1)
                """,
                (enabled, sale_id, enabled),
            )
            if update.rowcount == 0:
                raise ValueError(
                    "Confirme a venda e ative a verificação de titular."
                )

    def set_checkout_controls(
        self, sale_id: str, controls: CheckoutControls, *,
        expected: CheckoutControls,
    ) -> None:
        """Valide e atualize a política em uma única transação."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            row = connection.execute(
                """
                SELECT network_review_enabled, holder_verification_required
                FROM sale_sessions WHERE id = ?
                """,
                (sale_id,),
            ).fetchone()
            if row is None:
                raise ValueError("Venda não encontrada.")
            current = CheckoutControls(
                bool(row["network_review_enabled"]),
                bool(row["holder_verification_required"]),
            )
            if current == controls:
                return
            if current != expected:
                raise ValueError("A política da venda mudou após a decisão.")

            require_holder = controls.holder_verification_required
            connection.execute(
                """
                UPDATE sale_sessions
                SET network_review_enabled = ?, holder_verification_required = ?,
                    nominal_tickets_enabled = CASE
                        WHEN ? THEN nominal_tickets_enabled ELSE 0
                    END
                WHERE id = ?
                """,
                (controls.network_review_enabled, require_holder,
                 require_holder, sale_id),
            )

    def process_order(
        self,
        request: OrderRequest,
        created_at: datetime,
    ) -> Order:
        """Leia a cota e o estoque sob a mesma trava da compra."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            expire_reservations(connection, created_at)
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

            sale_row = _order_sale_state(connection, request)
            network_review_enabled = bool(sale_row["network_review_enabled"])
            verification_required = bool(
                sale_row["holder_verification_required"]
            )
            if network_review_enabled and request.network_label is None:
                raise ValueError("Informe a rede fictícia da compra.")

            refusal_reason = _check_sale_limits(
                connection, sale_row, request, verification_required,
            )
            matching_order_id = None
            reservation_expires_at = None
            if refusal_reason is not None:
                status = OrderStatus.REFUSED
            elif verification_required:
                status = OrderStatus.AWAITING_VERIFICATION
                reservation_expires_at = (
                    created_at + VERIFICATION_RESERVATION_DURATION
                )
            elif network_review_enabled:
                matching_order_id = _find_network_match(
                    connection, request, created_at,
                )
                status = (
                    OrderStatus.IN_REVIEW if matching_order_id
                    else OrderStatus.CONFIRMED
                )
            else:
                status = OrderStatus.CONFIRMED

            order = Order(
                request=request,
                unit_price_cents=sale_row["price_cents"],
                status=status,
                refusal_reason=refusal_reason,
                created_at=created_at,
                network_review_enabled=network_review_enabled,
                holder_verification_required=verification_required,
                reservation_expires_at=reservation_expires_at,
            )
            connection.execute(
                """
                INSERT INTO orders (
                    id, account_id, sale_id, quantity, unit_price_cents,
                    status, refusal_reason, created_at, network_label,
                    network_review_enabled, holder_verification_required,
                    reservation_expires_at, verification_method
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                    request.network_label,
                    order.network_review_enabled,
                    order.holder_verification_required,
                    (
                        reservation_expires_at.isoformat()
                        if reservation_expires_at is not None else None
                    ),
                    request.verification_method,
                ),
            )
            if order.status is OrderStatus.CONFIRMED:
                _confirm_order(connection, request)
            elif order.status is OrderStatus.AWAITING_VERIFICATION:
                change_stock(connection, request.sale_id, -request.quantity)
            elif matching_order_id is not None:
                _register_review(connection, request.id, matching_order_id)
            return order

    def list_orders(self, account_id: str) -> list[Order]:
        """Liste as tentativas da conta por data decrescente."""
        with closing(self._connect()) as connection:
            refresh_reservations(connection, self.clock())
            order_rows = connection.execute(
                """
                SELECT * FROM orders
                WHERE account_id = ?
                ORDER BY created_at DESC, id DESC
                """,
                (account_id,),
            ).fetchall()
        return [_order_from_row(order_row) for order_row in order_rows]

    def get_order(self, account_id: str, order_id: str) -> Order:
        """Retorne o pedido da conta com a reserva atualizada."""
        with closing(self._connect()) as connection:
            refresh_reservations(connection, self.clock())
            return _load_account_order(connection, account_id, order_id)

    def complete_verification(
        self,
        account_id: str,
        order_id: str,
        holder_code: str | None,
        resolved_at: datetime,
        *,
        administrator_id: str | None = None,
    ) -> Order:
        """Conclua a reserva e registre o resultado da verificação."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            expire_reservations(connection, resolved_at)
            order = _load_account_order(connection, account_id, order_id)
            method = order.request.verification_method
            if (method is VerificationMethod.ADMINISTRATIVE) != (
                administrator_id is not None
            ):
                raise ValueError(
                    "Use o procedimento de verificação do pedido."
                )
            if administrator_id is not None:
                require_administrator(connection, administrator_id)
            if order.reservation_expires_at is None:
                raise ValueError("Este pedido não passou por verificação.")
            if order.status is not OrderStatus.AWAITING_VERIFICATION:
                return order

            request = order.request
            change_stock(connection, request.sale_id, request.quantity)
            if administrator_id is not None:
                holder_code = administrative_holder_code(
                    connection, holder_code,
                )
            verified = _bind_holder(connection, account_id, holder_code)
            if administrator_id is not None:
                record_verification(
                    connection, order_id, administrator_id, verified,
                    resolved_at,
                )
            if not verified:
                return _set_order_result(
                    connection, order_id, OrderStatus.REFUSED,
                    RefusalReason.VERIFICATION_FAILED,
                )

            sale_row = _order_sale_state(connection, request)
            refusal_reason = _check_sale_limits(
                connection, sale_row, request, True,
            )
            if refusal_reason is not None:
                return _set_order_result(
                    connection, order_id, OrderStatus.REFUSED, refusal_reason,
                )
            if order.network_review_enabled:
                matching_order_id = _find_network_match(
                    connection, request, order.created_at,
                )
                if matching_order_id is not None:
                    _register_review(connection, order_id, matching_order_id)
                    return _set_order_result(
                        connection, order_id, OrderStatus.IN_REVIEW, None,
                    )

            updated_order = _set_order_result(
                connection, order_id, OrderStatus.CONFIRMED, None,
            )
            _confirm_order(connection, request)
            return updated_order

    def list_administrative_verifications(
        self,
    ) -> list[AdministrativeVerification]:
        """Liste reservas documentais pendentes e resultados anteriores."""
        with closing(self._connect()) as connection:
            refresh_reservations(connection, self.clock())
            rows = connection.execute(
                """
                SELECT orders.*, administrator_id, verified, decided_at
                FROM orders
                LEFT JOIN holder_verification_decisions
                    ON holder_verification_decisions.order_id = orders.id
                WHERE verification_method = 'administrative'
                  AND reservation_expires_at IS NOT NULL
                ORDER BY (status = 'awaiting_verification') DESC,
                         created_at DESC, id
                """,
            ).fetchall()
        return [
            AdministrativeVerification(
                order=_order_from_row(row),
                administrator_id=row["administrator_id"],
                verified=(
                    bool(row["verified"]) if row["verified"] is not None
                    else None
                ),
                decided_at=_parse_optional_timestamp(row["decided_at"]),
            )
            for row in rows
        ]

    def list_review_orders(self) -> list[Order]:
        """Liste as revisões pendentes antes das revisões concluídas."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT orders.* FROM orders
                JOIN order_reviews ON order_reviews.order_id = orders.id
                ORDER BY (status = 'in_review') DESC, created_at DESC, id
                """
            ).fetchall()
        return [_order_from_row(row) for row in rows]

    def get_review_details(self, order_id: str) -> ReviewDetails:
        """Recupere a tentativa relacionada e o histórico da análise."""
        with closing(self._connect()) as connection:
            review_row = _load_review(connection, order_id)
            matching_row = connection.execute(
                "SELECT * FROM orders WHERE id = ?",
                (review_row["matching_order_id"],),
            ).fetchone()

        return ReviewDetails(
            matching_order=_order_from_row(matching_row),
            appeal_text=review_row["appeal_text"],
            appealed_at=_parse_optional_timestamp(review_row["appealed_at"]),
            decision=(
                ReviewDecision(review_row["decision"])
                if review_row["decision"] else None
            ),
            decision_note=review_row["decision_note"],
            decided_at=_parse_optional_timestamp(review_row["decided_at"]),
        )

    def get_appeal(self, account_id: str, order_id: str) -> str | None:
        """Leia a contestação vinculada à conta fornecida."""
        with closing(self._connect()) as connection:
            review_row = connection.execute(
                """
                SELECT order_reviews.appeal_text
                FROM order_reviews
                JOIN orders ON orders.id = order_reviews.order_id
                WHERE orders.id = ? AND orders.account_id = ?
                """,
                (order_id, account_id),
            ).fetchone()
        return review_row["appeal_text"] if review_row else None

    def submit_appeal(
        self,
        account_id: str,
        order_id: str,
        appeal_text: str,
        appealed_at: datetime,
    ) -> None:
        """Registre uma contestação por pedido pendente da conta."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            review_row = _load_review(connection, order_id)
            if review_row["account_id"] != account_id:
                raise ValueError("Pedido indisponível para esta conta.")
            if review_row["appeal_text"] == appeal_text:
                return
            if review_row["status"] != OrderStatus.IN_REVIEW:
                raise ValueError("A análise deste pedido já foi encerrada.")
            if review_row["appeal_text"] is not None:
                raise ValueError("Este pedido já tem uma contestação.")
            connection.execute(
                """
                UPDATE order_reviews SET appeal_text = ?, appealed_at = ?
                WHERE order_id = ?
                """,
                (appeal_text, appealed_at.isoformat(), order_id),
            )

    def decide_review(
        self,
        order_id: str,
        decision: ReviewDecision,
        note: str,
        decided_at: datetime,
    ) -> Order:
        """Conclua a revisão e emita os ingressos aprovados."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            expire_reservations(connection, decided_at)
            review_row = _load_review(connection, order_id)
            order = _order_from_row(review_row)
            if order.status is not OrderStatus.IN_REVIEW:
                if review_row["decision"] == decision:
                    return order
                raise ValueError("A análise deste pedido já foi encerrada.")

            if decision is ReviewDecision.APPROVE:
                sale_row = _order_sale_state(connection, order.request)
                refusal_reason = _check_sale_limits(
                    connection, sale_row, order.request,
                    order.holder_verification_required,
                )
            else:
                refusal_reason = RefusalReason.REVIEW_REJECTED
            status = (
                OrderStatus.CONFIRMED if refusal_reason is None
                else OrderStatus.REFUSED
            )
            updated_order = _set_order_result(
                connection, order_id, status, refusal_reason,
            )
            connection.execute(
                """
                UPDATE order_reviews
                SET decision = ?, decision_note = ?, decided_at = ?
                WHERE order_id = ?
                """,
                (decision, note, decided_at.isoformat(), order_id),
            )
            if status is OrderStatus.CONFIRMED:
                _confirm_order(connection, order.request)
            return updated_order

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Consulte os ingressos pelo titular atual."""
        with closing(self._connect()) as connection:
            ticket_rows = connection.execute(
                """
                SELECT ticket_details.*,
                       (ticket_admissions.ticket_id IS NOT NULL) AS is_admitted
                FROM ticket_details
                LEFT JOIN ticket_admissions
                    ON ticket_admissions.ticket_id = ticket_details.id
                WHERE ticket_details.holder_account_id = ?
                ORDER BY ordered_at DESC, order_id, unit_number
                """,
                (holder_account_id,),
            ).fetchall()
        return [_ticket_from_row(row) for row in ticket_rows]

    def list_order_tickets(
        self, account_id: str, order_id: str,
    ) -> list[Ticket]:
        """Consulte os ingressos pelo pedido e comprador original."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT ticket_details.*,
                       (ticket_admissions.ticket_id IS NOT NULL) AS is_admitted
                FROM ticket_details
                LEFT JOIN ticket_admissions
                    ON ticket_admissions.ticket_id = ticket_details.id
                WHERE purchaser_id = ? AND order_id = ?
                ORDER BY unit_number
                """,
                (account_id, order_id),
            ).fetchall()
        return [_ticket_from_row(row) for row in rows]

    def list_transfer_recipients(
        self, source_account_id: str, *, require_document: bool = False,
    ) -> list[Account]:
        """Busque contas verificadas de outros titulares."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT destination.id, destination.display_name,
                       destination.username
                FROM accounts AS source
                JOIN accounts AS destination
                    ON destination.holder_code <> source.holder_code
                WHERE source.id = :account_id
                  AND (
                      (NOT :require_document AND
                       source.holder_code NOT GLOB :document_pattern)
                      OR (source.holder_code GLOB :document_pattern AND
                          destination.holder_code GLOB :document_pattern)
                  )
                ORDER BY destination.username
                """,
                {
                    "account_id": source_account_id,
                    "require_document": require_document,
                    "document_pattern": f"{ADMINISTRATIVE_HOLDER_PREFIX}*",
                },
            ).fetchall()
        return [Account(**dict(row)) for row in rows]

    def transfer_ticket(
        self, request: TransferRequest, transferred_at: datetime,
        *, require_document: bool = False,
    ) -> TicketTransfer:
        """Aplique a troca de titular com trava de escrita."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            return apply_ticket_transfer(
                connection, request, transferred_at,
                require_document=require_document,
            )

    def list_transfers(self, account_id: str | None) -> list[TicketTransfer]:
        """Consulte o registro das transferências concluídas."""
        with closing(self._connect()) as connection:
            rows = connection.execute(
                """
                SELECT * FROM ticket_transfer_history
                WHERE ? IS NULL OR source_account_id = ?
                                OR destination_account_id = ?
                ORDER BY transferred_at DESC, id DESC
                """,
                (account_id, account_id, account_id),
            ).fetchall()
        return [transfer_from_row(row) for row in rows]

    def get_ticket_presentation(
        self, ticket_id: str, holder_account_id: str, now: datetime,
    ) -> TicketPresentation:
        """Consulte a apresentação com a titularidade do banco."""
        with closing(self._connect()) as connection:
            return read_ticket_presentation(
                connection, ticket_id, holder_account_id, now,
            )

    def admit_ticket(
        self, code: str, presenter_account_id: str,
        clock: Callable[[], datetime],
    ) -> Admission:
        """Registre a entrada sob a mesma trava da titularidade."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            return record_admission(
                connection, code, presenter_account_id, clock(),
            )


def insert_account(connection: sqlite3.Connection, account: Account) -> None:
    """Insira a conta na transação atual e preserve nomes únicos."""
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


def _ticket_from_row(row: sqlite3.Row) -> Ticket:
    """Converta a consulta em um ingresso com a titularidade atual."""
    return Ticket(
        id=row["id"],
        order_id=row["order_id"],
        event_id=row["event_id"],
        holder_account_id=row["holder_account_id"],
        unit_number=row["unit_number"],
        face_value_cents=row["face_value_cents"],
        is_nominal=bool(row["is_nominal"]),
        holder_verified=bool(row["holder_verified"]),
        already_transferred=bool(row["already_transferred"]),
        is_admitted=bool(row["is_admitted"]),
    )


def _order_sale_state(
    connection: sqlite3.Connection,
    request: OrderRequest,
) -> sqlite3.Row:
    """Leia o estoque e a quantidade confirmada para a conta."""
    sale_row = connection.execute(
        """
        SELECT events.price_cents, sale_sessions.account_limit,
               sale_sessions.available_quantity,
               sale_sessions.network_review_enabled,
               sale_sessions.holder_verification_required,
               accounts.holder_code,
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
    return sale_row


def _check_sale_limits(
    connection: sqlite3.Connection,
    sale_row: sqlite3.Row,
    request: OrderRequest,
    use_holder_quota: bool,
) -> RefusalReason | None:
    """Aplique as regras de cota e estoque."""
    holder_code = sale_row["holder_code"] if use_holder_quota else None
    if (
        holder_code is not None
        and request.verification_method is VerificationMethod.ADMINISTRATIVE
        and not holder_code.startswith(ADMINISTRATIVE_HOLDER_PREFIX)
    ):
        holder_code = None
    purchased_quantity = sale_row["purchased_quantity"]
    if holder_code is not None:
        purchased_quantity = connection.execute(
            """
            SELECT COALESCE(SUM(orders.quantity), 0)
            FROM accounts
            JOIN orders ON orders.account_id = accounts.id
            WHERE holder_code = ? AND orders.sale_id = ?
              AND orders.status = 'confirmed'
            """,
            (holder_code, request.sale_id),
        ).fetchone()[0]
    refusal_reason = evaluate_order(
        requested_quantity=request.quantity,
        purchased_quantity=purchased_quantity,
        account_limit=sale_row["account_limit"],
        available_quantity=sale_row["available_quantity"],
    )
    if (
        holder_code is not None
        and refusal_reason is RefusalReason.ACCOUNT_LIMIT
    ):
        return RefusalReason.HOLDER_LIMIT
    return refusal_reason


def _load_account_order(
    connection: sqlite3.Connection, account_id: str, order_id: str,
) -> Order:
    """Localize um pedido pelo identificador e pela conta compradora."""
    row = connection.execute(
        "SELECT * FROM orders WHERE id = ? AND account_id = ?",
        (order_id, account_id),
    ).fetchone()
    if row is None:
        raise ValueError("Pedido indisponível para esta conta.")
    return _order_from_row(row)


def _bind_holder(
    connection: sqlite3.Connection, account_id: str, holder_code: str | None,
) -> bool:
    """Crie ou confira o vínculo de titular verificado."""
    if holder_code is None:
        return False
    row = connection.execute(
        """
        UPDATE accounts SET holder_code = ?
        WHERE id = ? AND (
            holder_code IS NULL OR holder_code = ?
            OR (? AND holder_code GLOB 'titular-*')
        )
        RETURNING id
        """,
        (
            holder_code, account_id, holder_code,
            holder_code.startswith(ADMINISTRATIVE_HOLDER_PREFIX),
        ),
    ).fetchone()
    return row is not None


def _set_order_result(
    connection: sqlite3.Connection,
    order_id: str,
    status: OrderStatus,
    refusal_reason: RefusalReason | None,
) -> Order:
    """Persista o novo estado e recupere o pedido atualizado."""
    updated_row = connection.execute(
        """
        UPDATE orders SET status = ?, refusal_reason = ?
        WHERE id = ?
        RETURNING *
        """,
        (status, refusal_reason, order_id),
    ).fetchone()
    return _order_from_row(updated_row)


def _register_review(
    connection: sqlite3.Connection, order_id: str, matching_order_id: str,
) -> None:
    """Vincule a tentativa que originou a revisão por rede."""
    connection.execute(
        """
        INSERT INTO order_reviews (order_id, matching_order_id)
        VALUES (?, ?)
        """,
        (order_id, matching_order_id),
    )


def _find_network_match(
    connection: sqlite3.Connection,
    request: OrderRequest,
    created_at: datetime,
) -> str | None:
    """Encontre outra conta na mesma rede dentro da janela da venda."""
    matching_row = connection.execute(
        """
        SELECT id FROM orders
        WHERE sale_id = ? AND network_label = ? AND account_id <> ?
          AND created_at BETWEEN ? AND ?
        ORDER BY created_at DESC, id LIMIT 1
        """,
        (
            request.sale_id,
            request.network_label,
            request.account_id,
            (created_at - NETWORK_REVIEW_WINDOW).isoformat(),
            (created_at + NETWORK_REVIEW_WINDOW).isoformat(),
        ),
    ).fetchone()
    return matching_row["id"] if matching_row else None


def _load_review(
    connection: sqlite3.Connection, order_id: str,
) -> sqlite3.Row:
    """Recupere o pedido e seu registro de revisão."""
    review_row = connection.execute(
        """
        SELECT orders.*, order_reviews.matching_order_id,
               order_reviews.appeal_text, order_reviews.appealed_at,
               order_reviews.decision, order_reviews.decision_note,
               order_reviews.decided_at
        FROM orders
        JOIN order_reviews ON order_reviews.order_id = orders.id
        WHERE orders.id = ?
        """,
        (order_id,),
    ).fetchone()
    if review_row is None:
        raise ValueError("Revisão não encontrada.")
    return review_row


def _confirm_order(
    connection: sqlite3.Connection, request: OrderRequest,
) -> None:
    """Baixe o estoque e emita ingressos na transação da confirmação."""
    change_stock(connection, request.sale_id, -request.quantity)
    _issue_tickets(connection, request)


def _parse_optional_timestamp(timestamp: str | None) -> datetime | None:
    """Converta uma data de revisão quando houver registro."""
    return datetime.fromisoformat(timestamp) if timestamp else None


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
            network_label=order_row["network_label"],
            verification_method=VerificationMethod(
                order_row["verification_method"],
            ),
        ),
        unit_price_cents=order_row["unit_price_cents"],
        status=OrderStatus(order_row["status"]),
        refusal_reason=(
            RefusalReason(refusal_reason) if refusal_reason else None
        ),
        created_at=datetime.fromisoformat(order_row["created_at"]),
        network_review_enabled=bool(order_row["network_review_enabled"]),
        holder_verification_required=bool(
            order_row["holder_verification_required"]
        ),
        reservation_expires_at=_parse_optional_timestamp(
            order_row["reservation_expires_at"]
        ),
    )
