"""Persistência de credenciais, sessões e rascunhos web no SQLite."""

from contextlib import closing
from datetime import datetime, timedelta

from ..application.access import SessionExpired
from ..domain.access import AccessRole, WebIdentity, WebSession
from ..domain.models import Account, OrderRequest, TransferRequest
from ..domain.policies import utc_now
from .reservations import expire_reservations
from .sqlite_repository import SQLiteTicketingRepository, insert_account


class SQLiteWebRepository(SQLiteTicketingRepository):
    """Repositório com os dados usados nos fluxos da interface web."""

    def initialize_demo_clock(self) -> None:
        """Inicie o relógio da base de demonstração na primeira abertura."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO web_demo_clock (id, instant) VALUES (1, ?)
                ON CONFLICT (id) DO NOTHING
                """,
                (utc_now().isoformat(),),
            )

    def demo_now(self) -> datetime:
        """Leia o instante de demonstração compartilhado entre sessões."""
        with closing(self._connect()) as connection:
            instant = connection.execute(
                "SELECT instant FROM web_demo_clock WHERE id = 1",
            ).fetchone()
        return datetime.fromisoformat(instant["instant"])

    def advance_demo_clock(
        self, seconds: int = 0, *, earliest: datetime | None = None,
    ) -> None:
        """Avance o relógio e expire as reservas que chegaram ao prazo."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            instant = connection.execute(
                "SELECT instant FROM web_demo_clock WHERE id = 1",
            ).fetchone()
            now = datetime.fromisoformat(instant["instant"])
            now += timedelta(seconds=seconds)
            if earliest is not None:
                now = max(now, earliest)
            connection.execute(
                "UPDATE web_demo_clock SET instant = ? WHERE id = 1",
                (now.isoformat(),),
            )
            expire_reservations(connection, now)

    def add_order_draft(self, draft: OrderRequest) -> None:
        """Guarde o pedido revisado até a confirmação pelo comprador."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO web_order_drafts (
                    id, account_id, sale_id, quantity, network_label
                )
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    draft.id, draft.account_id, draft.sale_id,
                    draft.quantity, draft.network_label,
                ),
            )

    def find_order_draft(
        self, account_id: str, draft_id: str,
    ) -> OrderRequest | None:
        """Recupere um rascunho pertencente ao comprador da sessão."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT id, account_id, sale_id, quantity, network_label
                FROM web_order_drafts
                WHERE id = ? AND account_id = ?
                """,
                (draft_id, account_id),
            ).fetchone()
        return OrderRequest(**dict(row)) if row is not None else None

    def add_transfer_draft(self, draft: TransferRequest) -> None:
        """Guarde o destino que o titular vai revisar antes do repasse."""
        with closing(self._connect()) as connection, connection:
            connection.execute(
                """
                INSERT INTO web_transfer_drafts (
                    id, ticket_id, source_account_id, destination_account_id
                ) VALUES (?, ?, ?, ?)
                """,
                (
                    draft.id, draft.ticket_id, draft.source_account_id,
                    draft.destination_account_id,
                ),
            )

    def find_transfer_draft(
        self, account_id: str, draft_id: str,
    ) -> TransferRequest | None:
        """Recupere a solicitação de repasse da conta de origem."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT id, ticket_id, source_account_id, destination_account_id
                FROM web_transfer_drafts
                WHERE id = ? AND source_account_id = ?
                """,
                (draft_id, account_id),
            ).fetchone()
        return TransferRequest(**dict(row)) if row is not None else None

    def create_credentials(
        self, account: Account, role: AccessRole, password_hash: str,
    ) -> None:
        """Grave as credenciais na mesma transação que cria a conta."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if role is AccessRole.ADMIN and connection.execute(
                "SELECT 1 FROM web_credentials WHERE role = 'admin'",
            ).fetchone():
                raise ValueError("O primeiro administrador já foi criado.")
            insert_account(connection, account)
            connection.execute(
                """
                INSERT INTO web_credentials (account_id, role, password_hash)
                VALUES (?, ?, ?)
                """,
                (account.id, role, password_hash),
            )

    def link_buyer(self, username: str, password_hash: str) -> None:
        """Vincule um comprador existente sem alterar conta ou pedidos."""
        with closing(self._connect()) as connection, connection:
            insertion = connection.execute(
                """
                INSERT INTO web_credentials (account_id, role, password_hash)
                SELECT id, 'buyer', ? FROM accounts WHERE username = ?
                ON CONFLICT (account_id) DO NOTHING
                """,
                (password_hash, username),
            )
            if insertion.rowcount == 0:
                raise ValueError(
                    "Comprador inexistente ou com credenciais já definidas."
                )

    def find_credentials(
        self, username: str,
    ) -> tuple[WebIdentity, str] | None:
        """Recupere a identidade e o hash de uma conta cadastrada."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT accounts.id, display_name, role, password_hash
                FROM accounts JOIN web_credentials ON account_id = accounts.id
                WHERE username = ?
                """,
                (username,),
            ).fetchone()
        if row is None:
            return None
        identity = WebIdentity(
            AccessRole(row["role"]), row["id"], row["display_name"],
        )
        return identity, row["password_hash"]

    def find_session(self, token_hash: str, now: int) -> WebSession | None:
        """Recupere uma sessão vigente por seu identificador armazenado."""
        with closing(self._connect()) as connection:
            row = connection.execute(
                """
                SELECT csrf_token, role, account_id, display_name
                FROM web_sessions
                LEFT JOIN accounts ON accounts.id = web_sessions.account_id
                WHERE token_hash = ? AND expires_at > ?
                """,
                (token_hash, now),
            ).fetchone()
        if row is None:
            return None
        identity = None
        if row["role"] is not None:
            identity = WebIdentity(
                AccessRole(row["role"]),
                row["account_id"],
                row["display_name"] or "Administração",
            )
        return WebSession(row["csrf_token"], identity)

    def replace_session(
        self,
        previous_hash: str | None,
        token_hash: str,
        session: WebSession | None,
        now: int,
        expires_at: int,
    ) -> None:
        """Rotacione a sessão em uma transação e descarte as expiradas."""
        with closing(self._connect()) as connection, connection:
            connection.execute("BEGIN IMMEDIATE")
            if previous_hash is not None:
                deletion = connection.execute(
                    """
                    DELETE FROM web_sessions
                    WHERE token_hash = ? AND expires_at > ?
                    """,
                    (previous_hash, now),
                )
                if deletion.rowcount == 0:
                    raise SessionExpired(
                        "A sessão expirou. Abra a página novamente."
                    )
            connection.execute(
                "DELETE FROM web_sessions WHERE expires_at <= ?", (now,),
            )
            if session is not None:
                identity = session.identity
                connection.execute(
                    """
                    INSERT INTO web_sessions (
                        token_hash, csrf_token, expires_at, role, account_id
                    ) VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        token_hash, session.csrf_token, expires_at,
                        identity.role if identity else None,
                        identity.account_id if identity else None,
                    ),
                )
