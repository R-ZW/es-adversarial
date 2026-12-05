"""Testes do QR rotativo na carteira e do uso único na portaria."""

from datetime import datetime, timedelta
from uuid import uuid4

from scalper_obliterator_3000.application.admissions import AdmissionService
from scalper_obliterator_3000.domain.admissions import (
    PresentationStatus,
    admission_window,
)
from scalper_obliterator_3000.domain.models import TransferRequest

from .support import TicketingTestCase


class GateTest(TicketingTestCase):
    """Apresentação do ingresso nominal e validação na entrada."""

    def setUp(self) -> None:
        """Compre um ingresso nominal verificado para Lia."""
        super().setUp()
        self.sales.set_holder_verification(self.sale.id, True)
        self.sales.set_nominal_tickets(self.sale.id, True)
        self.gate = AdmissionService(self.repository, self.clock)
        self.lia = self.add_buyer("lia")
        order = self.place_order(self.lia, 1)
        self.checkout.complete_verification(
            self.lia.id, order.request.id, "titular-lia",
        )
        [self.ticket] = self.tickets.list_order_tickets(
            self.lia.id, order.request.id,
        )
        self.opens_at, self.closes_at = admission_window(self.event.starts_at)

    def move_to(self, instant: datetime) -> None:
        """Leve o relógio do teste ao instante informado."""
        self.clock.instant = instant

    def current_code(self, holder_id: str) -> str:
        """Leia o código exibido agora na carteira do titular."""
        presentation = self.gate.get_ticket_presentation(
            self.ticket.id, holder_id,
        )
        self.assertIs(presentation.status, PresentationStatus.AVAILABLE)
        assert presentation.code is not None
        return presentation.code

    def test_hides_code_before_window(self) -> None:
        """Esconda o QR antes de 30 minutos do início do evento."""
        self.move_to(self.opens_at - timedelta(seconds=1))
        presentation = self.gate.get_ticket_presentation(
            self.ticket.id, self.lia.id,
        )
        self.assertIs(presentation.status, PresentationStatus.BEFORE_WINDOW)
        self.assertIsNone(presentation.code)

    def test_admits_current_code_only_once(self) -> None:
        """Registre a entrada com o código vigente e recuse o reuso."""
        self.move_to(self.opens_at)
        code = self.current_code(self.lia.id)
        admission = self.gate.admit_ticket(code, self.lia.id)
        self.assertEqual(admission.ticket_id, self.ticket.id)
        self.assertEqual(admission.admitted_at, self.opens_at)
        with self.assertRaisesRegex(ValueError, "já tem uma entrada"):
            self.gate.admit_ticket(code, self.lia.id)
        presentation = self.gate.get_ticket_presentation(
            self.ticket.id, self.lia.id,
        )
        self.assertIs(presentation.status, PresentationStatus.ADMITTED)
        [ticket] = self.tickets.list_tickets(self.lia.id)
        self.assertTrue(ticket.is_admitted)

    def test_refuses_code_from_previous_rotation(self) -> None:
        """Recuse o código copiado antes da última rotação."""
        self.move_to(self.opens_at)
        code = self.current_code(self.lia.id)
        self.clock.advance(30)
        with self.assertRaisesRegex(ValueError, "vencido"):
            self.gate.admit_ticket(code, self.lia.id)

    def test_refuses_entry_after_window(self) -> None:
        """Recuse a entrada e esconda o QR depois do fim da janela."""
        self.move_to(self.closes_at - timedelta(seconds=10))
        code = self.current_code(self.lia.id)
        self.move_to(self.closes_at)
        with self.assertRaisesRegex(ValueError, "Fora da janela"):
            self.gate.admit_ticket(code, self.lia.id)
        presentation = self.gate.get_ticket_presentation(
            self.ticket.id, self.lia.id,
        )
        self.assertIs(presentation.status, PresentationStatus.AFTER_WINDOW)

    def test_transfer_invalidates_previous_holder_code(self) -> None:
        """Recuse o código antigo depois do repasse e aceite o do novo titular."""
        noel = self.add_buyer("noel")
        order = self.place_order(noel, 1)
        self.checkout.complete_verification(
            noel.id, order.request.id, "titular-noel",
        )
        self.move_to(self.opens_at)
        old_code = self.current_code(self.lia.id)
        self.tickets.transfer_ticket(TransferRequest(
            uuid4().hex, self.ticket.id, self.lia.id, noel.id,
        ))
        with self.assertRaisesRegex(ValueError, "inválido para o titular"):
            self.gate.admit_ticket(old_code, noel.id)
        with self.assertRaisesRegex(ValueError, "indisponível"):
            self.gate.get_ticket_presentation(self.ticket.id, self.lia.id)
        admission = self.gate.admit_ticket(self.current_code(noel.id), noel.id)
        self.assertEqual(admission.ticket_id, self.ticket.id)

    def test_admitted_ticket_cannot_be_transferred(self) -> None:
        """Recuse o repasse de um ingresso que já entrou no evento."""
        noel = self.add_buyer("noel")
        self.move_to(self.opens_at)
        self.gate.admit_ticket(self.current_code(self.lia.id), self.lia.id)
        with self.assertRaisesRegex(ValueError, "entrada registrada"):
            self.tickets.transfer_ticket(TransferRequest(
                uuid4().hex, self.ticket.id, self.lia.id, noel.id,
            ))
