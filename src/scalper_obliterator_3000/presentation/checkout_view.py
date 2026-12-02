"""Telas de compra e histórico do comprador."""

from collections import Counter
from uuid import uuid4

import streamlit as st

from ..application.checkout import CheckoutService
from ..application.sales import SalesService
from ..application.tickets import TicketService
from ..domain.models import (
    Order,
    OrderRequest,
    OrderStatus,
    VerificationMethod,
)
from ..domain.networks import fictional_network_label
from .formatting import format_order_status, format_reais


def show_checkout(
    sales_service: SalesService,
    checkout_service: CheckoutService,
    account_id: str,
) -> None:
    """Selecione a venda, revise e confirme o pedido."""
    st.header("Comprar ingressos")
    open_entries = {
        entry.sale.id: (entry.event, entry.sale)
        for entry in sales_service.list_events()
        if entry.sale is not None
    }
    if not open_entries:
        st.info("Nenhum evento está com venda aberta.")
        return

    sale_labels = {
        sale_id: f"{event.name} · {event.starts_at:%d/%m/%Y %H:%M}"
        for sale_id, (event, _) in open_entries.items()
    }
    label_counts = Counter(sale_labels.values())
    for sale_id, label in sale_labels.items():
        if label_counts[label] > 1:
            sale_labels[sale_id] = f"{label} · {sale_id[:8]}"

    selected_sale_id = st.selectbox(
        "Evento",
        options=list(open_entries),
        format_func=sale_labels.__getitem__,
    )
    event, sale = open_entries[selected_sale_id]
    quota_label = (
        "por titular" if sale.holder_verification_required else "por conta"
    )
    st.write(
        f"{format_reais(event.price_cents)} por ingresso · "
        f"{sale.available_quantity} disponíveis · "
        f"Limite de {sale.account_limit} {quota_label}"
    )

    request: OrderRequest | None = st.session_state.get("checkout_request")
    if (
        request is None
        or request.account_id != account_id
        or request.sale_id != sale.id
    ):
        st.session_state.pop("checkout_request", None)
        st.session_state.pop("checkout_receipt", None)
        _show_order_draft(account_id, sale.id)
        return
    _show_order_confirmation(checkout_service, request, event.price_cents)


def _show_order_draft(account_id: str, sale_id: str) -> None:
    """Prepare a solicitação com a quantidade escolhida."""
    with st.form("order_quantity", enter_to_submit=False):
        quantity = st.number_input("Quantidade", min_value=1, step=1)
        network_label = st.text_input(
            "Rede fictícia",
            value=f"rede-{account_id[:8]}",
            max_chars=40,
        )
        if st.form_submit_button("Revisar pedido", type="primary"):
            try:
                st.session_state["checkout_request"] = OrderRequest(
                    id=uuid4().hex,
                    account_id=account_id,
                    sale_id=sale_id,
                    quantity=quantity,
                    network_label=fictional_network_label(network_label),
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()


def _show_order_confirmation(
    checkout_service: CheckoutService,
    request: OrderRequest,
    unit_price_cents: int,
) -> None:
    """Mostre o total e use o mesmo identificador ao confirmar."""
    st.subheader("Resumo do pedido")
    st.text(f"Quantidade · {request.quantity}")
    st.text(f"Total · {format_reais(request.quantity * unit_price_cents)}")
    st.caption("Pagamento simulado")
    receipt: Order | None = st.session_state.get("checkout_receipt")
    if receipt is not None:
        receipt = checkout_service.get_order(request.account_id, request.id)
    if receipt is None:
        submit_label = "Confirmar compra"
        reset_label = "Voltar à quantidade"
    else:
        submit_label = "Reenviar confirmação"
        reset_label = "Novo pedido"
        status_label = format_order_status(receipt)
        if receipt.status is OrderStatus.CONFIRMED:
            st.success(status_label)
        elif receipt.status in (
            OrderStatus.IN_REVIEW, OrderStatus.AWAITING_VERIFICATION,
        ):
            st.info(status_label)
        else:
            st.error(status_label)
        st.text(f"Pedido · {_format_order_code(receipt.request.id)}")

    if receipt is not None and receipt.status is (
        OrderStatus.AWAITING_VERIFICATION
    ):
        _show_verification_form(checkout_service, receipt)

    submit_column, reset_column = st.columns(2)
    if submit_column.button(
        submit_label,
        key=f"confirm_order_{request.id}",
        type="primary" if receipt is None else "secondary",
    ):
        try:
            st.session_state["checkout_receipt"] = (
                checkout_service.place_order(request)
            )
        except ValueError as error:
            st.error(str(error))
        else:
            st.rerun()
    if reset_column.button(reset_label, key=f"reset_order_{request.id}"):
        st.session_state.pop("checkout_request")
        st.session_state.pop("checkout_receipt", None)
        st.rerun()


def show_order_history(
    sales_service: SalesService,
    checkout_service: CheckoutService,
    ticket_service: TicketService,
    account_id: str,
) -> None:
    """Mostre os pedidos e seus desfechos para a conta ativa."""
    st.header("Meus pedidos")
    orders = checkout_service.list_orders(account_id)
    if not orders:
        st.info("Esta conta ainda não tem pedidos.")
        return

    event_names_by_sale = {
        entry.sale.id: entry.event.name
        for entry in sales_service.list_events()
        if entry.sale is not None
    }
    st.dataframe(
        [
            {
                "Pedido": _format_order_code(order.request.id),
                "Evento": event_names_by_sale[order.request.sale_id],
                "Data": order.created_at.astimezone().strftime(
                    "%d/%m/%Y %H:%M:%S"
                ),
                "Quantidade": order.request.quantity,
                "Total solicitado": format_reais(order.total_cents),
                "Resultado": format_order_status(order),
            }
            for order in orders
        ],
        hide_index=True,
    )
    orders_by_id = {order.request.id: order for order in orders}
    selected_order_id = st.selectbox(
        "Ver detalhes de um pedido",
        options=list(orders_by_id),
        index=None,
        placeholder="Selecione o código do pedido",
        format_func=_format_order_code,
    )
    if selected_order_id is not None:
        selected_order = orders_by_id[selected_order_id]
        _show_order_details(
            selected_order,
            event_names_by_sale[selected_order.request.sale_id],
            checkout_service,
            ticket_service,
        )


def _format_order_code(order_id: str) -> str:
    """Mostre o prefixo do código usado na confirmação."""
    return order_id[:8]


def _show_order_details(
    order: Order,
    event_name: str,
    checkout_service: CheckoutService,
    ticket_service: TicketService,
) -> None:
    """Exiba o desfecho e os ingressos da conta para o pedido."""
    st.subheader(f"Pedido {_format_order_code(order.request.id)}")
    st.text(event_name)
    st.write(f"Quantidade solicitada · {order.request.quantity}")
    st.write(f"Total solicitado · {format_reais(order.total_cents)}")

    request = order.request
    if order.status is OrderStatus.AWAITING_VERIFICATION:
        st.info(format_order_status(order))
        _show_verification_form(checkout_service, order)
        return

    appeal_text = checkout_service.get_appeal(request.account_id, request.id)
    if appeal_text is not None:
        st.caption("Contestação enviada")
        st.text(appeal_text)

    if order.status is OrderStatus.IN_REVIEW:
        st.info(format_order_status(order))
        st.caption("A análise não reserva ingressos.")
        if appeal_text is None:
            _show_appeal_form(checkout_service, request)
        return

    if order.status is OrderStatus.REFUSED:
        st.error(format_order_status(order))
        st.caption("Nenhum ingresso foi emitido para este pedido.")
        return

    st.success(format_order_status(order))
    st.subheader("Ingressos deste pedido")
    tickets = ticket_service.list_order_tickets(request.account_id, request.id)
    for ticket in tickets:
        st.text(f"Ingresso {ticket.unit_number} · {ticket.id}")
        if ticket.holder_account_id != request.account_id:
            st.caption("Titularidade transferida pela bilheteria.")


def _show_appeal_form(
    checkout_service: CheckoutService, request: OrderRequest,
) -> None:
    """Colete a contestação de um pedido em análise."""
    with st.form(f"appeal_{request.id}", enter_to_submit=False):
        appeal_text = st.text_area("Mensagem da contestação", max_chars=280)
        if st.form_submit_button("Enviar contestação"):
            try:
                checkout_service.submit_appeal(
                    request.account_id, request.id, appeal_text,
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()


def _show_verification_form(
    checkout_service: CheckoutService, order: Order,
) -> None:
    """Permita concluir a verificação local enquanto durar a reserva."""
    request = order.request
    expires_at = order.reservation_expires_at
    if expires_at is not None:
        deadline = expires_at.astimezone().strftime("%d/%m/%Y %H:%M:%S")
        st.caption(f"Ingressos reservados até {deadline}.")
    if request.verification_method is VerificationMethod.ADMINISTRATIVE:
        st.info("Conclua a conferência deste pedido na administração web.")
        return
    with st.form(f"verify_holder_{request.id}", enter_to_submit=False):
        code = st.text_input(
            "Código fictício do titular", placeholder="titular-ana",
            max_chars=40,
        )
        st.caption("Use um código de demonstração no formato titular-nome.")
        verify = st.form_submit_button("Concluir verificação", type="primary")
        fail = st.form_submit_button("Simular falha")
        if verify or fail:
            try:
                checkout_service.complete_verification(
                    request.account_id, request.id, code if verify else None,
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.rerun()
    st.button("Atualizar situação", key=f"refresh_verification_{request.id}")
