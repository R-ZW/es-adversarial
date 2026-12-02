"""Histórico e mensagens da transferência oficial de ingressos."""

import streamlit as st

from ..application.accounts import AccountService
from ..application.sales import SalesService
from ..application.tickets import TicketService
from ..domain.models import TransferRequest
from .formatting import format_reais


def show_transfer_history(
    sales_service: SalesService,
    account_service: AccountService,
    ticket_service: TicketService,
    *,
    account_id: str | None = None,
) -> None:
    """Mostre os repasses da conta ou de toda a bilheteria."""
    transfers = ticket_service.list_transfers(account_id)
    if account_id is None:
        st.header("Histórico de transferências")
        if not transfers:
            st.info("Nenhuma transferência registrada.")
    elif transfers:
        st.subheader("Transferências da conta")

    if not transfers:
        return
    accounts = {
        account.id: f"{account.display_name} (@{account.username})"
        for account in account_service.list_buyers()
    }
    event_names = {
        entry.event.id: entry.event.name
        for entry in sales_service.list_events()
    }
    for transfer in transfers:
        request = transfer.request
        with st.container(border=True):
            st.text(event_names[transfer.event_id])
            st.text(f"Ingresso · {request.ticket_id}")
            st.text(f"Origem · {accounts[request.source_account_id]}")
            st.text(f"Destino · {accounts[request.destination_account_id]}")
            st.text(
                f"Valor de face · {format_reais(transfer.face_value_cents)}"
            )
            transferred_at = transfer.transferred_at.astimezone()
            st.caption(transferred_at.strftime("%d/%m/%Y %H:%M:%S"))
            if account_id == request.source_account_id:
                st.button(
                    "Reenviar solicitação",
                    key=f"resend_transfer_{request.id}",
                    on_click=submit_transfer,
                    args=(
                        ticket_service, request,
                        "A transferência original já está registrada.",
                    ),
                )


def submit_transfer(
    ticket_service: TicketService,
    request: TransferRequest,
    success_message: str,
) -> None:
    """Envie a solicitação e registre a mensagem para a origem."""
    feedback_key = f"transfer_feedback_{request.source_account_id}"
    try:
        ticket_service.transfer_ticket(request)
    except ValueError as error:
        st.session_state[feedback_key] = (False, str(error))
    else:
        st.session_state[feedback_key] = (True, success_message)
