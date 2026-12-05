"""Testes da conferência documental feita pelo administrador."""

from uuid import uuid4

from scalper_obliterator_3000.domain.access import AccessRole
from scalper_obliterator_3000.domain.holder_documents import (
    ADMINISTRATIVE_HOLDER_PREFIX,
)
from scalper_obliterator_3000.domain.models import (
    Account,
    OrderStatus,
    VerificationMethod,
)

from .support import TicketingTestCase

CPF = "529.982.247-25"
CPF_DIGITS = "52998224725"


class DocumentCheckTest(TicketingTestCase):
    """Verificação presencial do titular no modo real."""

    def setUp(self) -> None:
        """Exija a verificação e prepare um comprador e um administrador."""
        super().setUp()
        self.sales.set_holder_verification(self.sale.id, True)
        self.ana = self.add_buyer("ana")
        self.admin = Account(uuid4().hex, "Administração", "admin-teste")
        self.repository.create_credentials(
            self.admin, AccessRole.ADMIN, "hash-de-teste",
        )
        self.order = self.place_order(
            self.ana, 1, method=VerificationMethod.ADMINISTRATIVE,
        )

    def test_confirms_order_checked_by_administrator(self) -> None:
        """Confirme o pedido conferido e registre quem decidiu."""
        confirmed = self.checkout.complete_administrative_verification(
            self.ana.id, self.order.request.id, self.admin.id, CPF,
        )
        self.assertIs(confirmed.status, OrderStatus.CONFIRMED)
        [record] = self.checkout.list_administrative_verifications()
        self.assertEqual(record.administrator_id, self.admin.id)
        self.assertTrue(record.verified)

    def test_stores_pseudonymous_link_instead_of_cpf(self) -> None:
        """Guarde só o vínculo pseudonimizado, sem o número do CPF."""
        self.checkout.complete_administrative_verification(
            self.ana.id, self.order.request.id, self.admin.id, CPF,
        )
        database = self.database_path.read_bytes()
        self.assertNotIn(CPF_DIGITS.encode(), database)
        self.assertNotIn(CPF.encode(), database)
        self.assertIn(ADMINISTRATIVE_HOLDER_PREFIX.encode(), database)

    def test_requires_administrator_account(self) -> None:
        """Recuse a conferência registrada por uma conta compradora."""
        bruno = self.add_buyer("bruno")
        with self.assertRaisesRegex(ValueError, "conta de administrador"):
            self.checkout.complete_administrative_verification(
                self.ana.id, self.order.request.id, bruno.id, CPF,
            )

    def test_refuses_synthetic_code_for_document_order(self) -> None:
        """Exija o procedimento documental no pedido que o pediu."""
        with self.assertRaisesRegex(ValueError, "procedimento de verificação"):
            self.checkout.complete_verification(
                self.ana.id, self.order.request.id, "titular-ana",
            )

    def test_invalid_cpf_keeps_reservation(self) -> None:
        """Recuse CPF inválido antes de encerrar a reserva."""
        with self.assertRaisesRegex(ValueError, "dígitos verificadores"):
            self.checkout.complete_administrative_verification(
                self.ana.id, self.order.request.id, self.admin.id,
                "529.982.247-26",
            )
        current = self.checkout.get_order(self.ana.id, self.order.request.id)
        self.assertIs(current.status, OrderStatus.AWAITING_VERIFICATION)
