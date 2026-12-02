"""QR da carteira e conferência manual na entrada do evento."""

from io import BytesIO

import qrcode
import streamlit as st

from ..application.accounts import AccountService
from ..application.admissions import AdmissionService
from ..domain.admissions import PresentationStatus
from ..domain.models import Ticket


@st.fragment(run_every=2)
def show_ticket_presentation(
    admission_service: AdmissionService, ticket: Ticket,
) -> None:
    """Atualize o QR do titular conforme a janela e a rotação."""
    try:
        presentation = admission_service.get_ticket_presentation(
            ticket.id, ticket.holder_account_id,
        )
    except ValueError as error:
        st.info(str(error))
        return

    if presentation.status is PresentationStatus.BEFORE_WINDOW:
        opens_at = presentation.opens_at.astimezone()
        st.info(f"QR disponível a partir de {opens_at:%d/%m/%Y às %H:%M}.")
    elif presentation.status is PresentationStatus.AFTER_WINDOW:
        st.info("A janela de entrada deste evento foi encerrada.")
    elif presentation.admitted_at is not None:
        admitted_at = presentation.admitted_at.astimezone()
        st.info(f"Entrada registrada em {admitted_at:%d/%m/%Y às %H:%M:%S}.")
    elif presentation.code is not None and presentation.expires_at is not None:
        expires_at = presentation.expires_at.astimezone()
        st.image(_render_qr(presentation.code), width=224)
        st.caption(f"Código vigente até {expires_at:%H:%M:%S}.")
        st.code(presentation.code, language=None, wrap_lines=True)


def show_admission_validation(
    admission_service: AdmissionService, account_service: AccountService,
) -> None:
    """Valide o QR e a conta informada pelo operador da entrada."""
    st.header("Validar entrada")
    labels = {
        account.id: f"{account.display_name} (@{account.username})"
        for account in account_service.list_buyers()
    }
    if not labels:
        st.info("Nenhuma conta de comprador está cadastrada.")
        return

    with st.form("validate_admission", enter_to_submit=False):
        presenter_id = st.selectbox(
            "Conta que apresenta",
            options=list(labels),
            format_func=labels.__getitem__,
            index=None,
            placeholder="Selecione a conta do titular",
        )
        code = st.text_input("Código do QR", max_chars=160)
        if st.form_submit_button("Validar entrada", type="primary"):
            if presenter_id is None:
                st.error("Selecione a conta de quem está apresentando o QR.")
                return
            try:
                admission = admission_service.admit_ticket(code, presenter_id)
            except ValueError as error:
                st.error(str(error))
            else:
                st.success("Entrada registrada.")
                st.text(admission.event_name)
                st.text(f"Ingresso · {admission.ticket_id}")
                admitted_at = admission.admitted_at.astimezone()
                st.caption(f"{admitted_at:%d/%m/%Y %H:%M:%S}")


def _render_qr(code: str) -> bytes:
    """Gere a imagem PNG do código textual para leitura pela catraca."""
    image = qrcode.make(code)
    with BytesIO() as output:
        image.save(output, format="PNG")
        return output.getvalue()
