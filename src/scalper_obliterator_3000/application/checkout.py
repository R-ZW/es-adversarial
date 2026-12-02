"""Casos de uso do checkout manual e do histórico do comprador."""

from datetime import UTC, datetime

from ..domain.models import Order, OrderRequest, ReviewDecision, ReviewDetails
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

    def list_review_orders(self) -> list[Order]:
        """Liste pedidos em análise e revisões concluídas."""
        return self.repository.list_review_orders()

    def get_review_details(self, order_id: str) -> ReviewDetails:
        """Consulte as evidências e as ações registradas na revisão."""
        return self.repository.get_review_details(order_id)

    def get_appeal(self, account_id: str, order_id: str) -> str | None:
        """Consulte a contestação enviada pela conta ativa."""
        return self.repository.get_appeal(account_id, order_id)

    def submit_appeal(self, account_id: str, order_id: str, text: str) -> None:
        """Valide e registre a contestação do comprador."""
        self.repository.submit_appeal(
            account_id, order_id, _validate_note(text), datetime.now(UTC),
        )

    def decide_review(
        self, order_id: str, decision: ReviewDecision, note: str,
    ) -> Order:
        """Valide a justificativa e aplique a decisão."""
        return self.repository.decide_review(
            order_id, decision, _validate_note(note), datetime.now(UTC),
        )


def _validate_note(text: str) -> str:
    """Exija uma mensagem curta na contestação e na decisão."""
    note = text.strip()
    if not 1 <= len(note) <= 280:
        raise ValueError("Informe uma mensagem de até 280 caracteres.")
    return note
