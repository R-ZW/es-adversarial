"""Carteira de ingressos da conta selecionada."""

from uuid import uuid4

import streamlit as st

from ..application.accounts import AccountService
from ..application.admissions import AdmissionService
from ..application.sales import SalesService
from ..application.tickets import TicketService
from ..domain.models import Ticket, TransferRequest
from .admissions_view import show_ticket_presentation
from .formatting import format_reais
from .transfers_view import show_transfer_history, submit_transfer


def show_wallet(
    sales_service: SalesService,
    account_service: AccountService,
    ticket_service: TicketService,
    admission_service: AdmissionService,
    account_id: str,
) -> None:
    """Exiba os ingressos cujo titular é o comprador ativo."""
    st.header("Meus ingressos")
    feedback = st.session_state.pop(f"transfer_feedback_{account_id}", None)
    if feedback is not None:
        succeeded, message = feedback
        if succeeded:
            st.success(message)
        else:
            st.error(message)

    tickets = ticket_service.list_tickets(account_id)
    if not tickets:
        st.info("Esta conta ainda não tem ingressos.")

    events_by_id = {
        entry.event.id: entry.event for entry in sales_service.list_events()
    }
    recipient_labels: dict[str, str] = {}
    if any(
        ticket.is_nominal
        and ticket.holder_verified
        and not ticket.already_transferred
        and not ticket.is_admitted
        for ticket in tickets
    ):
        recipients = ticket_service.list_transfer_recipients(account_id)
        recipient_labels = {
            recipient.id: f"{recipient.display_name} (@{recipient.username})"
            for recipient in recipients
        }
    for ticket in tickets:
        event = events_by_id[ticket.event_id]
        with st.container(border=True):
            st.text(event.name)
            st.caption(event.starts_at.strftime("%d/%m/%Y · %H:%M"))
            st.text(f"Código · {ticket.id}")
            st.caption(
                f"Pedido {ticket.order_id[:8]} · "
                f"Ingresso {ticket.unit_number}"
            )
            if ticket.is_nominal:
                if ticket.holder_verified:
                    show_ticket_presentation(admission_service, ticket)
                _show_transfer_options(
                    ticket_service, ticket, recipient_labels,
                )

    show_transfer_history(
        sales_service, account_service, ticket_service, account_id=account_id,
    )


def _show_transfer_options(
    ticket_service: TicketService,
    ticket: Ticket,
    recipient_labels: dict[str, str],
) -> None:
    """Exiba as opções de transferência para o ingresso."""
    st.caption("Ingresso nominal")
    if ticket.is_admitted:
        return
    if ticket.already_transferred:
        st.caption("Limite de uma transferência por ingresso atingido.")
        return
    if not ticket.holder_verified:
        st.caption("Vincule um titular verificado para transferir o ingresso.")
        return
    if not recipient_labels:
        st.caption(
            "Nenhuma conta verificada de outro titular está disponível."
        )
        return

    scope = f"{ticket.holder_account_id}_{ticket.id}"
    draft_key = f"transfer_draft_{scope}"
    if draft_key not in st.session_state:
        st.session_state[draft_key] = uuid4().hex
    recipient_key = f"transfer_recipient_{scope}"
    with st.form(f"transfer_{scope}", enter_to_submit=False):
        st.caption(
            f"Transferência pelo valor de face de "
            f"{format_reais(ticket.face_value_cents)} · Pagamento simulado"
        )
        st.selectbox(
            "Destinatário da transferência",
            options=list(recipient_labels),
            format_func=recipient_labels.__getitem__,
            index=None,
            key=recipient_key,
            placeholder="Selecione uma conta verificada",
        )
        st.form_submit_button(
            "Confirmar transferência",
            on_click=_submit_transfer_form,
            args=(
                ticket_service, ticket, st.session_state[draft_key],
                recipient_key,
            ),
        )


def _submit_transfer_form(
    ticket_service: TicketService,
    ticket: Ticket,
    request_id: str,
    recipient_key: str,
) -> None:
    """Leia o destinatário e processe a transferência."""
    destination_account_id: str | None = st.session_state.get(recipient_key)
    if destination_account_id is None:
        key = f"transfer_feedback_{ticket.holder_account_id}"
        st.session_state[key] = (False, "Selecione uma conta de destino.")
        return
    submit_transfer(
        ticket_service,
        TransferRequest(
            id=request_id,
            ticket_id=ticket.id,
            source_account_id=ticket.holder_account_id,
            destination_account_id=destination_account_id,
        ),
        "Transferência registrada.",
    )
