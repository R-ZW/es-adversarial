"""Testes da revisão por rede, da contestação e da decisão (política D2)."""

from scalper_obliterator_3000.domain.models import (
    Order,
    OrderStatus,
    RefusalReason,
    ReviewDecision,
)

from .support import TicketingTestCase


class NetworkReviewTest(TicketingTestCase):
    """Pedidos de contas diferentes na mesma rede e dentro da janela."""

    def setUp(self) -> None:
        """Ative a revisão por rede e cadastre dois compradores."""
        super().setUp()
        self.sales.set_network_review(self.sale.id, True)
        self.ana = self.add_buyer("ana")
        self.bruno = self.add_buyer("bruno")

    def held_order(self, quantity: int = 1) -> tuple[Order, Order]:
        """Confirme Ana e envie Bruno 30 segundos depois na mesma rede."""
        first = self.place_order(self.ana, 1, "rede-praca")
        self.clock.advance(30)
        return first, self.place_order(self.bruno, quantity, "rede-praca")

    def test_requires_network_label(self) -> None:
        """Exija a rede do pedido quando a revisão está ativa."""
        with self.assertRaisesRegex(ValueError, "rede fictícia"):
            self.place_order(self.ana, 1)

    def test_holds_second_account_on_same_network(self) -> None:
        """Retenha a segunda conta e aponte a tentativa relacionada."""
        first, held = self.held_order()
        self.assertIs(first.status, OrderStatus.CONFIRMED)
        self.assertIs(held.status, OrderStatus.IN_REVIEW)
        details = self.checkout.get_review_details(held.request.id)
        self.assertEqual(details.matching_order.request.id, first.request.id)
        self.assertIsNone(details.decision)
        self.assertEqual(self.current_sale().available_quantity, 15)
        self.assertEqual(self.ticket_count(self.bruno), 0)

    def test_confirms_other_networks_and_orders_outside_window(self) -> None:
        """Confirme redes diferentes e pedidos fora da janela de 60 s."""
        self.place_order(self.ana, 1, "rede-praca")
        other_network = self.place_order(self.bruno, 1, "rede-casa")
        self.clock.advance(61)
        late = self.place_order(self.add_buyer("lia"), 1, "rede-praca")
        self.assertIs(other_network.status, OrderStatus.CONFIRMED)
        self.assertIs(late.status, OrderStatus.CONFIRMED)

    def test_same_account_does_not_trigger_review(self) -> None:
        """Não retenha pedidos repetidos da mesma conta na mesma rede."""
        self.place_order(self.ana, 1, "rede-praca")
        again = self.place_order(self.ana, 1, "rede-praca")
        self.assertIs(again.status, OrderStatus.CONFIRMED)

    def test_approval_after_appeal_issues_tickets(self) -> None:
        """Confirme o pedido aprovado depois da contestação do comprador."""
        _, held = self.held_order()
        appeal = "Moro na mesma república da Ana."
        self.checkout.submit_appeal(self.bruno.id, held.request.id, appeal)
        self.assertEqual(
            self.checkout.get_appeal(self.bruno.id, held.request.id), appeal,
        )
        approved = self.checkout.decide_review(
            held.request.id, ReviewDecision.APPROVE, "Contestação conferida.",
        )
        self.assertIs(approved.status, OrderStatus.CONFIRMED)
        self.assertEqual(self.ticket_count(self.bruno), 1)
        self.assertEqual(self.current_sale().available_quantity, 14)
        details = self.checkout.get_review_details(held.request.id)
        self.assertIs(details.decision, ReviewDecision.APPROVE)
        self.assertIsNotNone(details.appealed_at)

    def test_rejection_refuses_without_changing_stock(self) -> None:
        """Recuse o pedido rejeitado sem mexer no estoque."""
        _, held = self.held_order()
        rejected = self.checkout.decide_review(
            held.request.id, ReviewDecision.REJECT, "Sem justificativa.",
        )
        self.assertIs(rejected.status, OrderStatus.REFUSED)
        self.assertIs(rejected.refusal_reason, RefusalReason.REVIEW_REJECTED)
        self.assertEqual(self.current_sale().available_quantity, 15)

    def test_approval_revalidates_account_quota(self) -> None:
        """Recuse a aprovação que faria a conta passar da cota."""
        _, held = self.held_order(quantity=2)
        extra = self.place_order(self.bruno, 3, "rede-bruno")
        self.assertIs(extra.status, OrderStatus.CONFIRMED)
        approved = self.checkout.decide_review(
            held.request.id, ReviewDecision.APPROVE, "Contestação conferida.",
        )
        self.assertIs(approved.status, OrderStatus.REFUSED)
        self.assertIs(approved.refusal_reason, RefusalReason.ACCOUNT_LIMIT)

    def test_only_owner_appeals_and_only_once(self) -> None:
        """Aceite uma contestação da conta dona do pedido, uma única vez."""
        _, held = self.held_order()
        order_id = held.request.id
        with self.assertRaisesRegex(ValueError, "indisponível"):
            self.checkout.submit_appeal(self.ana.id, order_id, "Não é meu.")
        self.checkout.submit_appeal(self.bruno.id, order_id, "Primeira.")
        self.checkout.submit_appeal(self.bruno.id, order_id, "Primeira.")
        with self.assertRaisesRegex(ValueError, "já tem uma contestação"):
            self.checkout.submit_appeal(self.bruno.id, order_id, "Segunda.")

    def test_validates_appeal_and_decision_text(self) -> None:
        """Exija mensagens de 1 a 280 caracteres na revisão."""
        _, held = self.held_order()
        for text in ("   ", "a" * 281):
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.checkout.submit_appeal(
                    self.bruno.id, held.request.id, text,
                )
            with self.subTest(text=text), self.assertRaises(ValueError):
                self.checkout.decide_review(
                    held.request.id, ReviewDecision.APPROVE, text,
                )

    def test_closed_review_keeps_first_decision(self) -> None:
        """Mantenha a primeira decisão e recuse mudanças posteriores."""
        _, held = self.held_order()
        order_id = held.request.id
        first = self.checkout.decide_review(
            order_id, ReviewDecision.APPROVE, "Contestação conferida.",
        )
        repeated = self.checkout.decide_review(
            order_id, ReviewDecision.APPROVE, "Contestação conferida.",
        )
        self.assertEqual(repeated.status, first.status)
        with self.assertRaisesRegex(ValueError, "já foi encerrada"):
            self.checkout.decide_review(
                order_id, ReviewDecision.REJECT, "Mudança de ideia.",
            )
        with self.assertRaisesRegex(ValueError, "já foi encerrada"):
            self.checkout.submit_appeal(self.bruno.id, order_id, "Tarde.")
        self.assertEqual(self.ticket_count(self.bruno), 1)
