"""Testes da verificação de titular e da cota por titular (política D3)."""

from datetime import timedelta

from scalper_obliterator_3000.domain.models import OrderStatus, RefusalReason

from .support import TicketingTestCase


class HolderVerificationTest(TicketingTestCase):
    """Reserva, conferência do código e cota compartilhada pelo titular."""

    def setUp(self) -> None:
        """Exija a verificação de titular nos pedidos da venda."""
        super().setUp()
        self.sales.set_holder_verification(self.sale.id, True)
        self.ana = self.add_buyer("ana")

    def test_reserves_stock_while_awaiting_verification(self) -> None:
        """Reserve as unidades por 60 segundos até a verificação."""
        order = self.place_order(self.ana, 2)
        self.assertIs(order.status, OrderStatus.AWAITING_VERIFICATION)
        self.assertEqual(
            order.reservation_expires_at, self.clock() + timedelta(seconds=60),
        )
        sale = self.current_sale()
        self.assertEqual(sale.available_quantity, 14)
        self.assertEqual(sale.reserved_quantity, 2)
        self.assertEqual(sale.sold_quantity, 0)
        self.assertEqual(sale.verification_count, 1)

    def test_confirms_order_after_valid_code(self) -> None:
        """Confirme o pedido e transforme a reserva em venda."""
        order = self.place_order(self.ana, 2)
        confirmed = self.checkout.complete_verification(
            self.ana.id, order.request.id, "titular-ana",
        )
        self.assertIs(confirmed.status, OrderStatus.CONFIRMED)
        self.assertEqual(self.ticket_count(self.ana), 2)
        sale = self.current_sale()
        self.assertEqual(sale.available_quantity, 14)
        self.assertEqual(sale.reserved_quantity, 0)
        self.assertEqual(sale.sold_quantity, 2)

    def test_refuses_invalid_code_and_releases_reservation(self) -> None:
        """Recuse o código inválido e devolva as unidades ao estoque."""
        order = self.place_order(self.ana, 2)
        refused = self.checkout.complete_verification(
            self.ana.id, order.request.id, "documento-falso",
        )
        self.assertIs(refused.refusal_reason, RefusalReason.VERIFICATION_FAILED)
        sale = self.current_sale()
        self.assertEqual(sale.available_quantity, 16)
        self.assertEqual(sale.reserved_quantity, 0)

    def test_shares_quota_between_accounts_of_same_holder(self) -> None:
        """Recuse outra conta com o mesmo titular depois da cota (P3)."""
        first = self.place_order(self.ana, 4)
        self.checkout.complete_verification(
            self.ana.id, first.request.id, "titular-ana",
        )
        bruno = self.add_buyer("bruno")
        second = self.place_order(bruno, 1)
        refused = self.checkout.complete_verification(
            bruno.id, second.request.id, "titular-ana",
        )
        self.assertIs(refused.refusal_reason, RefusalReason.HOLDER_LIMIT)
        self.assertEqual(self.current_sale().available_quantity, 12)

    def test_account_keeps_its_first_holder(self) -> None:
        """Recuse a troca do titular já vinculado à conta."""
        first = self.place_order(self.ana, 1)
        self.checkout.complete_verification(
            self.ana.id, first.request.id, "titular-ana",
        )
        second = self.place_order(self.ana, 1)
        refused = self.checkout.complete_verification(
            self.ana.id, second.request.id, "titular-outra",
        )
        self.assertIs(refused.refusal_reason, RefusalReason.VERIFICATION_FAILED)

    def test_expired_reservation_returns_stock(self) -> None:
        """Expire a reserva após 60 segundos e devolva as unidades."""
        order = self.place_order(self.ana, 2)
        self.clock.advance(60)
        expired = self.checkout.get_order(self.ana.id, order.request.id)
        self.assertIs(expired.refusal_reason, RefusalReason.RESERVATION_EXPIRED)
        self.assertEqual(self.current_sale().available_quantity, 16)
        late = self.checkout.complete_verification(
            self.ana.id, order.request.id, "titular-ana",
        )
        self.assertIs(late.refusal_reason, RefusalReason.RESERVATION_EXPIRED)
        self.assertEqual(self.ticket_count(self.ana), 0)

    def test_order_without_verification_cannot_be_verified(self) -> None:
        """Recuse a verificação de um pedido que não passou por ela."""
        self.sales.set_holder_verification(self.sale.id, False)
        order = self.place_order(self.ana, 1)
        self.assertIs(order.status, OrderStatus.CONFIRMED)
        with self.assertRaisesRegex(ValueError, "não passou por verificação"):
            self.checkout.complete_verification(
                self.ana.id, order.request.id, "titular-ana",
            )
