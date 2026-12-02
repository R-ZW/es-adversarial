"""Contratos de persistência da bilheteria."""

from datetime import datetime
from typing import Protocol

from ..domain.models import (
    Account,
    CatalogEntry,
    Event,
    Order,
    OrderRequest,
    SaleSession,
    Ticket,
)


class AccountRepository(Protocol):
    """Operações de persistência de contas de compradores."""

    def add_account(self, account: Account) -> None:
        """Grave a conta e rejeite um nome de usuário já cadastrado."""
        ...

    def list_accounts(self) -> list[Account]:
        """Retorne as contas disponíveis para seleção."""
        ...


class CatalogRepository(Protocol):
    """Operações de persistência usadas pelo catálogo."""

    def add_event(self, event: Event) -> None:
        """Persista um evento cadastrado."""
        ...

    def list_events(self) -> list[CatalogEntry]:
        """Retorne os eventos e suas sessões abertas."""
        ...

    def open_manual_sale(self, event_id: str, sale_id: str) -> SaleSession:
        """Crie a venda manual ou devolva a sessão existente."""
        ...


class OrderRepository(Protocol):
    """Operações que preservam a consistência dos pedidos e do saldo."""

    def process_order(
        self,
        request: OrderRequest,
        created_at: datetime,
    ) -> Order:
        """Grave o pedido e atualize o estoque na mesma transação."""
        ...

    def list_orders(self, account_id: str) -> list[Order]:
        """Retorne os pedidos pertencentes à conta consultada."""
        ...


class TicketRepository(Protocol):
    """Consultas à carteira de ingressos."""

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Retorne os ingressos do titular consultado."""
        ...
