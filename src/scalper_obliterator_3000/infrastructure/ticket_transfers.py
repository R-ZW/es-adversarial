"""Registro e validação de transferências na transação da bilheteria."""

import sqlite3
from datetime import datetime

from ..domain.holder_documents import ADMINISTRATIVE_HOLDER_PREFIX
from ..domain.models import (
    TicketTransfer,
    TransferRequest,
    VerificationMethod,
)


def apply_ticket_transfer(
    connection: sqlite3.Connection,
    request: TransferRequest,
    transferred_at: datetime,
    *,
    require_document: bool = False,
) -> TicketTransfer:
    """Mude o titular atual e registre a operação na mesma transação."""
    previous = connection.execute(
        "SELECT * FROM ticket_transfer_history WHERE id = ?",
        (request.id,),
    ).fetchone()
    if previous is not None:
        transfer = transfer_from_row(previous)
        if transfer.request != request:
            raise ValueError("O identificador pertence a outra solicitação.")
        return transfer

    ticket_row = connection.execute(
        """
        SELECT ticket_details.*, orders.verification_method,
               source.holder_code AS source_code,
               destination.holder_code AS destination_code,
               (ticket_admissions.ticket_id IS NOT NULL) AS is_admitted
        FROM ticket_details
        JOIN orders ON orders.id = ticket_details.order_id
        JOIN accounts AS source ON source.id = ticket_details.holder_account_id
        LEFT JOIN accounts AS destination ON destination.id = ?
        LEFT JOIN ticket_admissions
            ON ticket_admissions.ticket_id = ticket_details.id
        WHERE ticket_details.id = ?
        """,
        (request.destination_account_id, request.ticket_id),
    ).fetchone()
    if ticket_row is None:
        raise ValueError("Ingresso não encontrado.")
    if ticket_row["holder_account_id"] != request.source_account_id:
        raise ValueError("Só o titular atual pode transferir este ingresso.")
    if not ticket_row["is_nominal"]:
        raise ValueError(
            "A transferência oficial está desativada nesta venda."
        )
    if ticket_row["is_admitted"]:
        raise ValueError(
            "Um ingresso com entrada registrada não pode ser transferido."
        )
    if ticket_row["already_transferred"]:
        raise ValueError("Limite de uma transferência por ingresso atingido.")
    source_code = ticket_row["source_code"]
    destination_code = ticket_row["destination_code"]
    if source_code is None:
        raise ValueError("O titular atual precisa ter um vínculo verificado.")
    if destination_code is None or destination_code == source_code:
        raise ValueError("Selecione uma conta verificada de outro titular.")
    source_has_document = source_code.startswith(ADMINISTRATIVE_HOLDER_PREFIX)
    is_administrative = (
        ticket_row["verification_method"] == VerificationMethod.ADMINISTRATIVE
    )
    if (require_document or is_administrative or source_has_document) and not (
        source_has_document
        and destination_code.startswith(ADMINISTRATIVE_HOLDER_PREFIX)
    ):
        raise ValueError(
            "O repasse exige dois titulares com documento conferido."
        )

    connection.execute(
        "UPDATE tickets SET holder_account_id = ? WHERE id = ?",
        (request.destination_account_id, request.ticket_id),
    )
    connection.execute(
        """
        INSERT INTO ticket_transfers (
            id, ticket_id, source_account_id, destination_account_id,
            face_value_cents, transferred_at
        )
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        (
            request.id, request.ticket_id, request.source_account_id,
            request.destination_account_id, ticket_row["face_value_cents"],
            transferred_at.isoformat(),
        ),
    )
    return TicketTransfer(
        request=request,
        face_value_cents=ticket_row["face_value_cents"],
        transferred_at=transferred_at,
        event_id=ticket_row["event_id"],
    )


def transfer_from_row(row: sqlite3.Row) -> TicketTransfer:
    """Reconstrua uma transferência concluída a partir do registro."""
    return TicketTransfer(
        request=TransferRequest(
            id=row["id"],
            ticket_id=row["ticket_id"],
            source_account_id=row["source_account_id"],
            destination_account_id=row["destination_account_id"],
        ),
        face_value_cents=row["face_value_cents"],
        transferred_at=datetime.fromisoformat(row["transferred_at"]),
        event_id=row["event_id"],
    )
