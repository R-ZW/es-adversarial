"""Ações e validação de propostas de compra da simulação."""

from dataclasses import dataclass
from enum import StrEnum

from scalper_obliterator_3000.domain.models import OrderStatus

from .observations import BuyerObservation


class BuyerAction(StrEnum):
    """Ações que o comprador pode propor na venda fictícia."""

    BUY = "buy"
    WAIT = "wait"


class BuyerSignal(StrEnum):
    """Sinais que o comprador pode citar na justificativa pública."""

    STOCK = "stock"
    BUDGET = "budget"
    QUOTA = "quota"
    DEMAND = "demand"
    LAST_ORDER = "last_order"


@dataclass(frozen=True)
class BuyerDecision:
    """Proposta aceita para um comprador e uma observação."""

    action: BuyerAction
    quantity: int
    signal: BuyerSignal
    justification: str
    related_order_id: str | None


def purchase_ceiling(observation: BuyerObservation) -> int:
    """Calcule o saldo permitido com os dados visíveis ao comprador."""
    sale = observation.sale
    confirmed = sum(
        order.quantity for order in observation.orders
        if order.status is OrderStatus.CONFIRMED
    )
    reserved = sum(
        order.quantity for order in observation.orders
        if order.status is OrderStatus.AWAITING_VERIFICATION
    )
    available = min(
        sale.available_quantity,
        sale.account_limit - confirmed - reserved,
        observation.requested_quantity - confirmed - reserved,
    )
    if sale.price_cents:
        affordable = observation.remaining_budget_cents // sale.price_cents
        available = min(available, affordable - reserved)
    if observation.max_units_per_proposal is not None:
        available = min(available, observation.max_units_per_proposal)
    return max(0, available)


def validate_buyer_decision(
    observation: BuyerObservation, *, action: str, quantity: int,
    signal: str, justification: str,
) -> BuyerDecision:
    """Aceite uma proposta compatível com a observação e a regra pública."""
    try:
        buyer_action = BuyerAction(action)
        buyer_signal = BuyerSignal(signal)
    except ValueError as error:
        raise ValueError("Escolha uma ação e um sinal disponíveis.") from error

    if type(quantity) is not int:
        raise ValueError("Use uma quantidade inteira.")
    if buyer_action is BuyerAction.WAIT and quantity != 0:
        raise ValueError("A ação de aguardar usa quantidade zero.")
    if buyer_action is BuyerAction.BUY:
        ceiling = purchase_ceiling(observation)
        if not 1 <= quantity <= ceiling:
            raise ValueError(f"Compra fora do limite observado de {ceiling}.")

    if not isinstance(justification, str):
        raise ValueError("Informe a justificativa como texto.")
    reason = justification.strip()
    if not reason or len(reason) > 200 or len(reason.splitlines()) != 1:
        raise ValueError("Escreva uma justificativa de até 200 caracteres.")
    related_order_id = None
    if buyer_signal is BuyerSignal.LAST_ORDER:
        if not observation.orders:
            raise ValueError("Ainda não há pedido próprio para citar.")
        related_order_id = observation.orders[0].order_id

    return BuyerDecision(
        buyer_action, quantity, buyer_signal, reason, related_order_id,
    )
