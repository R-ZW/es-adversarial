"""Testes da transferência oficial de ingressos nominais (D4)."""

from uuid import uuid4

from scalper_obliterator_3000.domain.models import (
    Account,
    Ticket,
    TicketTransfer,
    TransferRequest,
)

from .support import TicketingTestCase


class NominalTransferTest(TicketingTestCase):
    """Repasse entre titulares verificados pelo valor de face."""

    def setUp(self) -> None:
        """Ative ingressos nominais e prepare Lia e Noel verificados."""
        super().setUp()
        self.sales.set_holder_verification(self.sale.id, True)
        self.sales.set_nominal_tickets(self.sale.id, True)
        self.lia = self.add_buyer("lia")
        self.noel = self.add_buyer("noel")
        self.ticket = self.buy_verified(self.lia, "titular-lia")
        self.buy_verified(self.noel, "titular-noel")

    def buy_verified(self, account: Account, code: str) -> Ticket:
        """Compre um ingresso e conclua a verificação com o código dado."""
        order = self.place_order(account, 1)
        self.checkout.complete_verification(account.id, order.request.id, code)
        return self.tickets.list_order_tickets(account.id, order.request.id)[0]

    def transfer(
        self, source: Account, destination: Account,
        request_id: str | None = None,
    ) -> TicketTransfer:
        """Transfira o ingresso de Lia entre as contas informadas."""
        return self.tickets.transfer_ticket(TransferRequest(
            request_id or uuid4().hex, self.ticket.id, source.id,
            destination.id,
        ))

    def test_moves_ticket_to_verified_recipient(self) -> None:
        """Passe o ingresso à carteira de Noel e registre o repasse."""
        transfer = self.transfer(self.lia, self.noel)
        self.assertEqual(transfer.face_value_cents, self.price_cents)
        self.assertEqual(transfer.event_id, self.event.id)
        lia_ids = [ticket.id for ticket in self.tickets.list_tickets(self.lia.id)]
        self.assertNotIn(self.ticket.id, lia_ids)
        received = {
            ticket.id: ticket
            for ticket in self.tickets.list_tickets(self.noel.id)
        }[self.ticket.id]
        self.assertTrue(received.already_transferred)
        [history] = self.tickets.list_transfers()
        self.assertEqual(history.request, transfer.request)

    def test_original_order_shows_new_holder(self) -> None:
        """Mostre no pedido original que a titularidade mudou."""
        self.transfer(self.lia, self.noel)
        [ticket] = self.tickets.list_order_tickets(
            self.lia.id, self.ticket.order_id,
        )
        self.assertEqual(ticket.holder_account_id, self.noel.id)

    def test_allows_a_single_transfer_per_ticket(self) -> None:
        """Recuse um segundo repasse do mesmo ingresso."""
        self.transfer(self.lia, self.noel)
        with self.assertRaisesRegex(ValueError, "uma transferência"):
            self.transfer(self.noel, self.lia)

    def test_only_current_holder_can_transfer(self) -> None:
        """Recuse o repasse pedido por quem não é o titular atual."""
        with self.assertRaisesRegex(ValueError, "titular atual"):
            self.transfer(self.noel, self.lia)

    def test_requires_verified_recipient(self) -> None:
        """Recuse destino sem verificação e não o ofereça na lista."""
        bruno = self.add_buyer("bruno")
        with self.assertRaisesRegex(ValueError, "conta verificada"):
            self.transfer(self.lia, bruno)
        recipients = self.tickets.list_transfer_recipients(self.lia.id)
        self.assertEqual([account.id for account in recipients], [self.noel.id])

    def test_resending_transfer_returns_registered_result(self) -> None:
        """Devolva a mesma transferência no reenvio da confirmação."""
        request_id = uuid4().hex
        first = self.transfer(self.lia, self.noel, request_id)
        self.assertEqual(self.transfer(self.lia, self.noel, request_id), first)
        self.assertEqual(len(self.tickets.list_transfers()), 1)

    def test_requires_nominal_tickets(self) -> None:
        """Recuse o repasse quando a venda desativa ingressos nominais."""
        self.sales.set_nominal_tickets(self.sale.id, False)
        with self.assertRaisesRegex(ValueError, "desativada"):
            self.transfer(self.lia, self.noel)


class NominalPolicyTest(TicketingTestCase):
    """Dependência entre ingressos nominais e verificação de titular."""

    def test_nominal_tickets_require_holder_verification(self) -> None:
        """Recuse D4 em uma venda sem verificação de titular."""
        with self.assertRaisesRegex(ValueError, "verificação de titular"):
            self.sales.set_nominal_tickets(self.sale.id, True)

    def test_disabling_verification_disables_nominal_tickets(self) -> None:
        """Desligue D4 junto com a verificação de titular."""
        self.sales.set_holder_verification(self.sale.id, True)
        self.sales.set_nominal_tickets(self.sale.id, True)
        self.sales.set_holder_verification(self.sale.id, False)
        self.assertFalse(self.current_sale().nominal_tickets_enabled)
