"""Casos de uso da carteira e da transferência oficial de ingressos."""

from collections.abc import Callable
from datetime import datetime

from ..domain.models import Account, Ticket, TicketTransfer, TransferRequest
from ..domain.policies import utc_now
from .ports import TicketRepository


class TicketService:
    """Serviço de consulta e transferência de ingressos."""

    def __init__(
        self,
        repository: TicketRepository,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Receba o repositório que armazena os ingressos."""
        self.repository = repository
        self.clock = clock

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Liste os ingressos atuais da conta selecionada."""
        return self.repository.list_tickets(holder_account_id)

    def list_order_tickets(
        self, account_id: str, order_id: str,
    ) -> list[Ticket]:
        """Consulte os ingressos emitidos para o pedido da conta."""
        return self.repository.list_order_tickets(account_id, order_id)

    def list_transfer_recipients(
        self, source_account_id: str, *, require_document: bool = False,
    ) -> list[Account]:
        """Liste quem pode receber ingressos desta conta."""
        return self.repository.list_transfer_recipients(
            source_account_id, require_document=require_document,
        )

    def transfer_ticket(
        self, request: TransferRequest, *, require_document: bool = False,
    ) -> TicketTransfer:
        """Conclua uma transferência pelo valor de face simulado."""
        return self.repository.transfer_ticket(
            request, self.clock(), require_document=require_document,
        )

    def list_transfers(
        self, account_id: str | None = None,
    ) -> list[TicketTransfer]:
        """Consulte transferências da conta ou de toda a bilheteria."""
        return self.repository.list_transfers(account_id)
