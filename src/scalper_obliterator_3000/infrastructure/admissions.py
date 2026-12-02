"""Leitura da titularidade e registro transacional de entradas."""

import hmac
import sqlite3
from datetime import datetime
from secrets import token_bytes

from ..domain.admissions import (
    Admission,
    PresentationStatus,
    TicketPresentation,
    admission_window,
    parse_presentation,
    presentation_expiry,
    presentation_slot,
    sign_presentation,
)


def initialize_signing_key(connection: sqlite3.Connection) -> None:
    """Grave uma chave local para manter os códigos entre reinícios."""
    if connection.execute("SELECT 1 FROM admission_signing_key").fetchone():
        return
    with connection:
        connection.execute(
            """
            INSERT INTO admission_signing_key (id, secret) VALUES (1, ?)
            ON CONFLICT (id) DO NOTHING
            """,
            (token_bytes(32),),
        )


def read_ticket_presentation(
    connection: sqlite3.Connection,
    ticket_id: str,
    holder_account_id: str,
    now: datetime,
) -> TicketPresentation:
    """Disponibilize o QR para o titular atual dentro da janela."""
    ticket = _load_admission_ticket(connection, ticket_id, holder_account_id)
    opens_at, closes_at = admission_window(
        datetime.fromisoformat(ticket["starts_at"])
    )
    if ticket["admitted_at"] is not None:
        return TicketPresentation(
            PresentationStatus.ADMITTED, opens_at, closes_at,
            admitted_at=datetime.fromisoformat(ticket["admitted_at"]),
        )
    if now < opens_at:
        return TicketPresentation(
            PresentationStatus.BEFORE_WINDOW, opens_at, closes_at,
        )
    if now >= closes_at:
        return TicketPresentation(
            PresentationStatus.AFTER_WINDOW, opens_at, closes_at,
        )

    slot = presentation_slot(now)
    signature = sign_presentation(
        _read_signing_key(connection), ticket_id, holder_account_id, slot,
    )
    return TicketPresentation(
        PresentationStatus.AVAILABLE, opens_at, closes_at,
        code=f"v1.{ticket_id}.{slot}.{signature}",
        expires_at=presentation_expiry(slot, closes_at),
    )


def record_admission(
    connection: sqlite3.Connection,
    code: str,
    presenter_account_id: str,
    now: datetime,
) -> Admission:
    """Confira o titular, a vigência e o uso anterior na transação."""
    ticket_id, slot, signature = parse_presentation(code)
    ticket = _load_admission_ticket(
        connection, ticket_id, presenter_account_id,
    )
    expected_signature = sign_presentation(
        _read_signing_key(connection), ticket_id, presenter_account_id, slot,
    )
    if not hmac.compare_digest(signature, expected_signature):
        raise ValueError("Código QR inválido para o titular atual.")
    if ticket["admitted_at"] is not None:
        raise ValueError("Este ingresso já tem uma entrada registrada.")
    opens_at, closes_at = admission_window(
        datetime.fromisoformat(ticket["starts_at"])
    )
    if not opens_at <= now < closes_at:
        raise ValueError("Fora da janela de entrada do evento.")
    if slot != presentation_slot(now):
        raise ValueError("Código QR vencido. Use o código atual da carteira.")

    connection.execute(
        """
        INSERT INTO ticket_admissions (
            ticket_id, holder_account_id, admitted_at
        )
        VALUES (?, ?, ?)
        """,
        (ticket_id, presenter_account_id, now.isoformat()),
    )
    return Admission(ticket_id, ticket["event_name"], now)


def _load_admission_ticket(
    connection: sqlite3.Connection,
    ticket_id: str,
    holder_account_id: str,
) -> sqlite3.Row:
    """Localize o ingresso nominal pela conta titular verificada."""
    row = connection.execute(
        """
        SELECT ticket_details.is_nominal, ticket_details.holder_verified,
               events.name AS event_name, events.starts_at,
               ticket_admissions.admitted_at
        FROM ticket_details
        JOIN events ON events.id = ticket_details.event_id
        LEFT JOIN ticket_admissions
            ON ticket_admissions.ticket_id = ticket_details.id
        WHERE ticket_details.id = ? AND ticket_details.holder_account_id = ?
        """,
        (ticket_id, holder_account_id),
    ).fetchone()
    if row is None:
        raise ValueError("Ingresso indisponível para a conta selecionada.")
    if not row["is_nominal"] or not row["holder_verified"]:
        raise ValueError(
            "A apresentação exige ingresso nominal e titular verificado."
        )
    return row


def _read_signing_key(connection: sqlite3.Connection) -> bytes:
    """Recupere a chave usada para assinar os códigos da bilheteria."""
    return connection.execute(
        "SELECT secret FROM admission_signing_key WHERE id = 1"
    ).fetchone()["secret"]
