"""Casos de uso do checkout manual e do histórico do comprador."""

from datetime import UTC, datetime

from ..domain.models import Order, OrderRequest
from .ports import OrderRepository


class CheckoutService:
    """Processamento de compras com pagamento simulado."""

    def __init__(self, repository: OrderRepository) -> None:
        """Receba o repositório que mantém os pedidos e o estoque."""
        self.repository = repository

    def place_order(self, request: OrderRequest) -> Order:
        """Processe a compra ou devolva o resultado do mesmo envio."""
        return self.repository.process_order(request, datetime.now(UTC))

    def list_orders(self, account_id: str) -> list[Order]:
        """Consulte as tentativas de compra da conta selecionada."""
        return self.repository.list_orders(account_id)
