"""Contratos de persistência de contas, catálogo e vendas."""

from typing import Protocol

from ..domain.models import Account, CatalogEntry, Event, SaleSession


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
