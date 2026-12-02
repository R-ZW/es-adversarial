"""Ponto de entrada da bilheteria no Streamlit."""

import sys
from pathlib import Path

import streamlit as st

from scalper_obliterator_3000.application.accounts import AccountService
from scalper_obliterator_3000.application.admissions import AdmissionService
from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.application.tickets import TicketService
from scalper_obliterator_3000.domain.policies import utc_now
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)
from scalper_obliterator_3000.presentation.accounts_view import select_buyer
from scalper_obliterator_3000.presentation.admissions_view import (
    show_admission_validation,
)
from scalper_obliterator_3000.presentation.checkout_view import (
    show_checkout,
    show_order_history,
)
from scalper_obliterator_3000.presentation.demo_clock import (
    get_demo_clock,
    show_demo_clock,
)
from scalper_obliterator_3000.presentation.events_view import (
    show_catalog,
    show_event_management,
)
from scalper_obliterator_3000.presentation.reviews_view import show_reviews
from scalper_obliterator_3000.presentation.transfers_view import (
    show_transfer_history,
)
from scalper_obliterator_3000.presentation.wallet_view import show_wallet


def main() -> None:
    """Configure a bilheteria e abra a área escolhida."""
    st.set_page_config(page_title="ScalperObliterator3000")
    st.title("ScalperObliterator3000")

    repository_root = Path(__file__).resolve().parents[1]
    demo_clock = get_demo_clock() if "--demo-clock" in sys.argv[1:] else None
    clock = demo_clock.now if demo_clock is not None else utc_now
    database_name = (
        "ticketing-demo.sqlite3" if demo_clock else "ticketing.sqlite3"
    )
    database_path = repository_root / "tmp" / database_name
    repository = SQLiteTicketingRepository(database_path, clock)
    repository.initialize()
    sales_service = SalesService(repository)
    account_service = AccountService(repository)
    checkout_service = CheckoutService(repository, clock)
    ticket_service = TicketService(repository, clock)
    admission_service = AdmissionService(repository, clock)
    if demo_clock is not None:
        show_demo_data(repository)
        show_demo_clock(demo_clock, sales_service)

    selected_role = st.sidebar.radio(
        "Perfil",
        ("Visitante", "Comprador", "Administração"),
    )
    if selected_role == "Administração":
        st.text("Perfil ativo · Administração")
        admin_area = st.sidebar.radio(
            "Área da administração",
            (
                "Eventos", "Fila de revisão", "Transferências",
                "Validar entrada",
            ),
        )
        if admin_area == "Fila de revisão":
            show_reviews(sales_service, account_service, checkout_service)
        elif admin_area == "Transferências":
            show_transfer_history(
                sales_service, account_service, ticket_service,
            )
        elif admin_area == "Validar entrada":
            show_admission_validation(admission_service, account_service)
        else:
            show_event_management(sales_service)
        return

    buyer = None
    if selected_role == "Comprador":
        buyer = select_buyer(account_service)

    if buyer is None:
        st.text("Perfil ativo · Visitante")
        show_catalog(sales_service)
        return

    st.text(
        f"Perfil ativo · Comprador · {buyer.display_name} "
        f"(@{buyer.username})"
    )
    buyer_area = st.sidebar.radio(
        "Área do comprador",
        ("Catálogo", "Comprar ingressos", "Meus pedidos", "Meus ingressos"),
    )
    if buyer_area == "Comprar ingressos":
        show_checkout(sales_service, checkout_service, buyer.id)
    elif buyer_area == "Meus pedidos":
        show_order_history(
            sales_service,
            checkout_service,
            ticket_service,
            buyer.id,
        )
    elif buyer_area == "Meus ingressos":
        show_wallet(
            sales_service, account_service, ticket_service,
            admission_service, buyer.id,
        )
    else:
        show_catalog(sales_service)


def show_demo_data(repository: SQLiteTicketingRepository) -> None:
    """Permita carregar os exemplos somente no banco de demonstração."""
    with st.sidebar.expander("Dados de demonstração"):
        st.caption("Adiciona dois eventos com venda aberta e quatro contas.")
        if st.button("Carregar exemplos"):
            try:
                created = repository.load_demo_data()
            except ValueError as error:
                st.error(str(error))
            else:
                if created:
                    st.success("Dados de demonstração carregados.")
                else:
                    st.info("Os dados de demonstração já estão disponíveis.")


if __name__ == "__main__":
    main()
