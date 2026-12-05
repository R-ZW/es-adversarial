"""Testes do checkout com a cota por conta (política D1)."""

from uuid import uuid4

from scalper_obliterator_3000.domain.models import (
    OrderRequest,
    OrderStatus,
    RefusalReason,
)

from .support import TicketingTestCase


class AccountQuotaTest(TicketingTestCase):
    """Compra confirmada, cota somada e estoque da venda."""

    def test_confirms_order_and_issues_one_ticket_per_unit(self) -> None:
        """Confirme a compra, emita um ingresso por unidade e baixe o saldo."""
        ana = self.add_buyer("ana")
        order = self.place_order(ana, 3)
        self.assertIs(order.status, OrderStatus.CONFIRMED)
        self.assertIsNone(order.refusal_reason)
        self.assertEqual(order.total_cents, 7500)
        units = [ticket.unit_number for ticket in self.tickets.list_tickets(
            ana.id,
        )]
        self.assertEqual(sorted(units), [1, 2, 3])
        self.assertEqual(self.current_sale().available_quantity, 13)

    def test_refuses_order_that_exceeds_quota_with_previous_ones(self) -> None:
        """Some as compras anteriores da conta antes de aceitar outra."""
        ana = self.add_buyer("ana")
        self.place_order(ana, 3)
        refused = self.place_order(ana, 2)
        self.assertIs(refused.status, OrderStatus.REFUSED)
        self.assertIs(refused.refusal_reason, RefusalReason.ACCOUNT_LIMIT)
        self.assertEqual(self.current_sale().available_quantity, 13)
        self.assertEqual(self.ticket_count(ana), 3)

    def test_refuses_quantity_above_remaining_stock(self) -> None:
        """Recuse o pedido maior que o saldo e preserve o estoque."""
        for username in ("ana", "bruno", "lia"):
            self.place_order(self.add_buyer(username), 4)
        noel = self.add_buyer("noel")
        self.place_order(noel, 3)
        refused = self.place_order(self.add_buyer("rui"), 2)
        self.assertIs(refused.refusal_reason, RefusalReason.INSUFFICIENT_STOCK)
        self.assertEqual(self.current_sale().available_quantity, 1)

    def test_resending_same_request_does_not_buy_twice(self) -> None:
        """Devolva o mesmo pedido no reenvio sem baixar o estoque de novo."""
        ana = self.add_buyer("ana")
        request = OrderRequest(uuid4().hex, ana.id, self.sale.id, 2)
        first = self.checkout.place_order(request)
        self.assertEqual(self.checkout.place_order(request), first)
        self.assertEqual(self.current_sale().available_quantity, 14)
        self.assertEqual(self.ticket_count(ana), 2)

    def test_rejects_reused_identifier_with_other_content(self) -> None:
        """Recuse um identificador repetido com outra quantidade."""
        ana = self.add_buyer("ana")
        order_id = uuid4().hex
        self.checkout.place_order(OrderRequest(order_id, ana.id, self.sale.id, 1))
        with self.assertRaisesRegex(ValueError, "outro pedido"):
            self.checkout.place_order(
                OrderRequest(order_id, ana.id, self.sale.id, 2),
            )

    def test_rejects_unknown_account(self) -> None:
        """Recuse o pedido de uma conta que não existe na bilheteria."""
        with self.assertRaisesRegex(ValueError, "Conta ou venda"):
            self.checkout.place_order(
                OrderRequest(uuid4().hex, "inexistente", self.sale.id, 1),
            )


class MultipleAccountsTest(TicketingTestCase):
    """Limite do pressuposto P1: a cota conta contas, não pessoas."""

    capacity = 20

    def test_five_accounts_gather_twenty_tickets_under_d1(self) -> None:
        """Mostre que cinco contas reúnem vinte ingressos sem quebrar a cota."""
        accounts = [self.add_buyer(f"conta-{index}") for index in range(5)]
        orders = [self.place_order(account, 4) for account in accounts]
        self.assertTrue(all(
            order.status is OrderStatus.CONFIRMED for order in orders
        ))
        self.assertEqual(
            sum(self.ticket_count(account) for account in accounts), 20,
        )
        self.assertEqual(self.current_sale().available_quantity, 0)
