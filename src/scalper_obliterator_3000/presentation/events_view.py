"""Telas do catálogo público e da administração de eventos."""

import re
from datetime import date, datetime, time
from decimal import Decimal
from string import punctuation

import streamlit as st

from ..application.sales import SalesService
from ..domain.models import CatalogEntry
from .formatting import format_reais


def show_catalog(sales_service: SalesService) -> None:
    """Exiba o catálogo público e a disponibilidade dos ingressos."""
    st.header("Catálogo de eventos")
    catalog_entries = sales_service.list_events()
    if not catalog_entries:
        st.info("Nenhum evento cadastrado.")
    for catalog_entry in catalog_entries:
        _show_event_card(
            catalog_entry,
            sales_service,
            allow_opening_sale=False,
        )


def show_event_management(sales_service: SalesService) -> None:
    """Exiba o cadastro de eventos e a abertura de vendas."""
    st.header("Administração de eventos")
    with st.form("create_event", clear_on_submit=False):
        st.subheader("Cadastrar evento")
        event_name = st.text_input("Nome do evento", max_chars=120)
        date_column, time_column = st.columns(2)
        event_date = date_column.date_input(
            "Data do evento",
            value=date.today(),
            format="DD/MM/YYYY",
        )
        event_time = time_column.time_input("Horário local", value=time(20))
        price_column, capacity_column, limit_column = st.columns(3)
        price_text = price_column.text_input(
            "Preço de face (R$)",
            placeholder="49,90",
            max_chars=15,
        )
        capacity = capacity_column.number_input(
            "Capacidade",
            min_value=1,
            value=100,
        )
        account_limit = limit_column.number_input(
            "Limite por conta",
            min_value=1,
            value=4,
        )

        if st.form_submit_button("Cadastrar evento", type="primary"):
            try:
                sales_service.create_event(
                    name=event_name,
                    starts_at=datetime.combine(event_date, event_time),
                    price_cents=_parse_price_cents(price_text),
                    capacity=capacity,
                    account_limit=account_limit,
                )
            except ValueError as error:
                st.error(str(error))
            else:
                st.success("Evento cadastrado. Abra a venda na lista abaixo.")

    st.subheader("Eventos cadastrados")
    catalog_entries = sales_service.list_events()
    if not catalog_entries:
        st.info("Cadastre um evento para abrir a venda.")
    for catalog_entry in catalog_entries:
        _show_event_card(catalog_entry, sales_service, allow_opening_sale=True)


def _show_event_card(
    catalog_entry: CatalogEntry,
    sales_service: SalesService,
    *,
    allow_opening_sale: bool,
) -> None:
    """Exiba os dados do evento e o estado de sua venda."""
    event = catalog_entry.event
    sale = catalog_entry.sale
    account_limit = event.account_limit if sale is None else sale.account_limit
    quota_label = "por conta"
    if sale is not None and sale.holder_verification_required:
        quota_label = "por titular"
    with st.container(border=True):
        escaped_title = "".join(
            f"\\{character}" if character in punctuation else character
            for character in event.name
        )
        st.subheader(escaped_title)
        st.caption(event.starts_at.strftime("%d/%m/%Y · %H:%M"))
        st.write(
            f"{format_reais(event.price_cents)} por ingresso · "
            f"Limite de {account_limit} {quota_label}"
        )

        if sale is not None:
            st.write(
                f"**Venda aberta** · {sale.available_quantity} de "
                f"{sale.initial_capacity} disponíveis"
            )
            if allow_opening_sale:
                enabled = sale.network_review_enabled
                st.caption(
                    "Revisão por rede compartilhada · "
                    f"{'Ativada' if enabled else 'Desativada'}"
                )
                st.button(
                    "Desativar revisão por rede" if enabled
                    else "Ativar revisão por rede",
                    key=f"network_review_{sale.id}",
                    on_click=sales_service.set_network_review,
                    args=(sale.id, not enabled),
                )
                required = sale.holder_verification_required
                st.caption(
                    "Verificação de titular · "
                    f"{'Ativada' if required else 'Desativada'}"
                )
                st.button(
                    "Desativar verificação de titular" if required
                    else "Ativar verificação de titular",
                    key=f"holder_verification_{sale.id}",
                    on_click=sales_service.set_holder_verification,
                    args=(sale.id, not required),
                )
                nominal = sale.nominal_tickets_enabled
                st.caption(
                    "Ingressos nominais · "
                    f"{'Ativados' if nominal else 'Desativados'}"
                )
                st.button(
                    "Desativar ingressos nominais" if nominal
                    else "Ativar ingressos nominais",
                    key=f"nominal_tickets_{sale.id}",
                    disabled=not required,
                    help="A política exige verificação de titular.",
                    on_click=sales_service.set_nominal_tickets,
                    args=(sale.id, not nominal),
                )
                if required or sale.verification_count:
                    st.text(
                        f"Disponíveis {sale.available_quantity} · "
                        f"Reservados {sale.reserved_quantity} · "
                        f"Vendidos {sale.sold_quantity}"
                    )
                    st.caption(
                        "Pedidos encaminhados para verificação · "
                        f"{sale.verification_count}"
                    )
        elif allow_opening_sale:
            st.write(
                "Venda ainda fechada · "
                f"Capacidade de {event.capacity} ingressos"
            )
            st.button(
                "Abrir venda",
                key=f"open_sale_{event.id}",
                on_click=sales_service.open_manual_sale,
                args=(event.id,),
            )
        else:
            st.write("Venda ainda fechada")


def _parse_price_cents(price_text: str) -> int:
    """Converta o preço de face em centavos sem arredondamento."""
    price_text = price_text.strip()
    if not re.fullmatch(r"[0-9]{1,12}(?:[,.][0-9]{1,2})?", price_text):
        raise ValueError(
            "Informe um preço de face válido, como 49,90 ou 0,00."
        )
    return int(Decimal(price_text.replace(",", ".")) * 100)
