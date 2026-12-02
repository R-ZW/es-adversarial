"""Casos de uso para o catálogo de eventos e a abertura de vendas."""

from datetime import datetime
from uuid import uuid4

from ..domain.models import CatalogEntry, CheckoutControls, Event, SaleSession
from .ports import CatalogRepository


class SalesService:
    """Serviço de cadastro de eventos e abertura de vendas."""

    def __init__(self, repository: CatalogRepository) -> None:
        """Receba o repositório usado pelos casos de uso."""
        self.repository = repository

    def create_event(
        self,
        *,
        name: str,
        starts_at: datetime,
        price_cents: int,
        capacity: int,
        account_limit: int = 4,
    ) -> None:
        """Valide e cadastre um evento com um identificador próprio."""
        event = Event(
            id=uuid4().hex,
            name=name.strip(),
            starts_at=starts_at,
            price_cents=price_cents,
            capacity=capacity,
            account_limit=account_limit,
        )
        self.repository.add_event(event)

    def list_events(self) -> list[CatalogEntry]:
        """Liste os eventos com o estado atual de suas vendas."""
        return self.repository.list_events()

    def open_manual_sale(self, event_id: str) -> SaleSession:
        """Abra a venda manual ou recupere a sessão já existente."""
        return self.repository.open_manual_sale(event_id, uuid4().hex)

    def set_network_review(self, sale_id: str, enabled: bool) -> None:
        """Configure a revisão por rede para os próximos pedidos."""
        self.repository.set_network_review(sale_id, enabled)

    def set_holder_verification(self, sale_id: str, required: bool) -> None:
        """Configure a verificação para os próximos pedidos."""
        self.repository.set_holder_verification(sale_id, required)

    def set_nominal_tickets(self, sale_id: str, enabled: bool) -> None:
        """Configure a política de ingressos nominais da venda."""
        self.repository.set_nominal_tickets(sale_id, enabled)

    def set_checkout_controls(
        self, sale_id: str, controls: CheckoutControls, *,
        expected: CheckoutControls,
    ) -> None:
        """Aplique em conjunto os controles para pedidos futuros."""
        self.repository.set_checkout_controls(
            sale_id, controls, expected=expected,
        )
