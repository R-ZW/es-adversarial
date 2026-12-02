"""Contrato de persistência do catálogo e das vendas."""

from typing import Protocol

from ..domain.models import CatalogEntry, Event, SaleSession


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
