"""Vínculo pseudonimizado e registro da conferência de titular."""

import sqlite3
from datetime import datetime
from hmac import digest
from secrets import token_bytes

from ..domain.holder_documents import ADMINISTRATIVE_HOLDER_PREFIX


def require_administrator(
    connection: sqlite3.Connection, administrator_id: str,
) -> None:
    """Confira o papel de quem registra a conferência documental."""
    result = connection.execute(
        """
        SELECT 1 FROM web_credentials WHERE account_id = ? AND role = 'admin'
        """,
        (administrator_id,),
    ).fetchone()
    if result is None:
        raise ValueError("A conferência requer uma conta de administrador.")


def administrative_holder_code(
    connection: sqlite3.Connection, document: str | None,
) -> str | None:
    """Derive um vínculo estável sem guardar o número do documento."""
    if document is None:
        return None
    row = connection.execute(
        "SELECT secret FROM holder_verification_key WHERE id = 1",
    ).fetchone()
    if row is None:
        secret = token_bytes(32)
        connection.execute(
            "INSERT INTO holder_verification_key (id, secret) VALUES (1, ?)",
            (secret,),
        )
    else:
        secret = row["secret"]
    code = digest(secret, document.encode("ascii"), "sha256").hex()
    return f"{ADMINISTRATIVE_HOLDER_PREFIX}{code}"


def record_verification(
    connection: sqlite3.Connection,
    order_id: str,
    administrator_id: str,
    verified: bool,
    decided_at: datetime,
) -> None:
    """Registre o resultado administrativo na transação do pedido."""
    connection.execute(
        """
        INSERT INTO holder_verification_decisions (
            order_id, administrator_id, verified, decided_at
        ) VALUES (?, ?, ?, ?)
        """,
        (order_id, administrator_id, verified, decided_at.isoformat()),
    )
