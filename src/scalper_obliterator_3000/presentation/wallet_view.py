"""Carteira de ingressos da conta selecionada."""

import streamlit as st

from ..application.sales import SalesService
from ..application.tickets import TicketService


def show_wallet(
    sales_service: SalesService,
    ticket_service: TicketService,
    account_id: str,
) -> None:
    """Exiba os ingressos cujo titular é o comprador ativo."""
    st.header("Meus ingressos")
    tickets = ticket_service.list_tickets(account_id)
    if not tickets:
        st.info("Esta conta ainda não tem ingressos.")
        return

    events_by_id = {
        entry.event.id: entry.event for entry in sales_service.list_events()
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
