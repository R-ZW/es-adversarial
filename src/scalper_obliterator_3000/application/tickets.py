"""Consulta à carteira de ingressos do comprador."""

from ..domain.models import Ticket
from .ports import TicketRepository


class TicketService:
    """Serviço de consulta de ingressos por titular."""

    def __init__(self, repository: TicketRepository) -> None:
        """Receba o repositório que armazena os ingressos."""
        self.repository = repository

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Liste os ingressos atuais da conta selecionada."""
        return self.repository.list_tickets(holder_account_id)
