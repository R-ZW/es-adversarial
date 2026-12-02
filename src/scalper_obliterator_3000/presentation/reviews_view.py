"""Fila administrativa de revisão dos pedidos sinalizados por rede."""

from datetime import datetime

import streamlit as st

from ..application.accounts import AccountService
from ..application.checkout import CheckoutService
from ..application.sales import SalesService
from ..domain.models import Order, OrderStatus, ReviewDecision
from .formatting import format_order_status, format_shared_network


def show_reviews(
    sales_service: SalesService,
    account_service: AccountService,
    checkout_service: CheckoutService,
) -> None:
    """Selecione uma revisão pendente ou concluída."""
    st.header("Fila de revisão")
    orders = checkout_service.list_review_orders()
    if not orders:
        st.info("Nenhum pedido foi encaminhado para revisão.")
        return

    events_by_sale = {
        entry.sale.id: entry.event.name
        for entry in sales_service.list_events() if entry.sale is not None
    }
    accounts_by_id = {
        buyer.id: f"{buyer.display_name} (@{buyer.username})"
        for buyer in account_service.list_buyers()
    }
    orders_by_id = {order.request.id: order for order in orders}
    labels_by_id: dict[str, str] = {}
    for order_id, order in orders_by_id.items():
        status = (
            "Em análise" if order.status is OrderStatus.IN_REVIEW
            else "Concluída"
        )
        labels_by_id[order_id] = (
            f"{status} · {order_id[:8]} · "
            f"{events_by_sale[order.request.sale_id]}"
        )
    order_id = st.selectbox(
        "Pedido em revisão ou concluído",
        options=list(orders_by_id),
        format_func=labels_by_id.__getitem__,
    )
    _show_review(checkout_service, orders_by_id[order_id], accounts_by_id)


def _show_review(
    checkout_service: CheckoutService,
    order: Order,
    accounts_by_id: dict[str, str],
) -> None:
    """Exiba o sinal, as tentativas relacionadas e o desfecho."""
    request = order.request
    details = checkout_service.get_review_details(request.id)
    matching_order = details.matching_order
    matching_request = matching_order.request

    st.subheader(f"Pedido {request.id[:8]}")
    st.text(f"Comprador · {accounts_by_id[request.account_id]}")
    st.text(f"Quantidade · {request.quantity}")
    st.write(format_order_status(order))
    if order.network_review_enabled:
        st.caption("Controle no envio · Revisão por rede ativada")
    st.subheader("Sinal e histórico")
    signal, value = format_shared_network(request.network_label)
    st.text(f"{signal} · {value}")
    st.text(f"Pedido recebido em {_format_timestamp(order.created_at)}")
    if order.holder_verification_required:
        st.caption("Verificação de titular concluída antes da revisão.")
    st.text(
        f"Tentativa relacionada · {matching_request.id[:8]} · "
        f"{accounts_by_id[matching_request.account_id]}"
    )
    st.text(
        f"{_format_timestamp(matching_order.created_at)} · "
        f"{matching_request.quantity} ingresso(s) · "
        f"{format_order_status(matching_order)}"
    )

    st.subheader("Contestação")
    if details.appealed_at is not None:
        st.caption(f"Enviada em {_format_timestamp(details.appealed_at)}")
        st.text(details.appeal_text)
    else:
        st.write(
            "Aguardando contestação do comprador."
            if details.decision is None else "Nenhuma contestação foi enviada."
        )

    st.subheader("Decisão")
    if details.decided_at is not None:
        action = (
            "Aprovar" if details.decision is ReviewDecision.APPROVE
            else "Recusar"
        )
        st.text(f"{action} · {_format_timestamp(details.decided_at)}")
        st.text(details.decision_note)
    elif order.status is OrderStatus.IN_REVIEW:
        _show_decision_form(checkout_service, request.id)


def _show_decision_form(
    checkout_service: CheckoutService, order_id: str,
) -> None:
    """Processe a decisão do administrador com uma justificativa."""
    with st.form(f"decision_{order_id}", enter_to_submit=False):
        note = st.text_area("Justificativa", max_chars=280)
        approve = st.form_submit_button("Aprovar", type="primary")
        reject = st.form_submit_button("Recusar")
        if approve or reject:
            decision = ReviewDecision.APPROVE if approve else (
                ReviewDecision.REJECT
            )
            try:
                checkout_service.decide_review(order_id, decision, note)
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()


def _format_timestamp(timestamp: datetime) -> str:
    """Formate o momento de uma ação no horário local."""
    return timestamp.astimezone().strftime("%d/%m/%Y %H:%M:%S")
