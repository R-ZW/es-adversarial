"""Cadastro e seleção local de contas no Streamlit."""

import streamlit as st

from ..application.accounts import AccountService
from ..domain.models import Account


def select_buyer(account_service: AccountService) -> Account | None:
    """Selecione um comprador pelo identificador da conta."""
    with st.sidebar:
        _show_buyer_registration(account_service)
        buyers_by_id = {
            buyer.id: buyer for buyer in account_service.list_buyers()
        }
        if not buyers_by_id:
            st.info("Cadastre um comprador para selecionar uma conta.")
            return None

        buyer_labels = {
            buyer.id: f"{buyer.display_name} (@{buyer.username})"
            for buyer in buyers_by_id.values()
        }
        if "buyer_selector" not in st.session_state:
            st.session_state["buyer_selector"] = st.session_state.get(
                "selected_buyer_id"
            )
        selected_buyer_id = st.selectbox(
            "Conta de comprador",
            options=list(buyer_labels),
            index=None,
            format_func=buyer_labels.__getitem__,
            key="buyer_selector",
            placeholder="Selecione uma conta",
        )

    st.session_state["selected_buyer_id"] = selected_buyer_id
    if selected_buyer_id is None:
        return None
    return buyers_by_id[selected_buyer_id]


def _show_buyer_registration(account_service: AccountService) -> None:
    """Cadastre uma conta fictícia e selecione o comprador criado."""
    with st.expander("Cadastrar comprador"):
        with st.form("register_buyer"):
            display_name = st.text_input("Nome de exibição", max_chars=80)
            username = st.text_input("Nome de usuário", max_chars=30)
            if st.form_submit_button("Cadastrar conta", type="primary"):
                try:
                    buyer = account_service.register_buyer(
                        display_name,
                        username,
                    )
                except ValueError as error:
                    st.error(str(error))
                else:
                    st.session_state["buyer_selector"] = buyer.id
                    st.success("Conta cadastrada e selecionada.")
