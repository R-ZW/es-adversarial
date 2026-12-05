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
    POLICY = "policy"
    POLICY_CHANGE = "policy_change"
    ORDER_OUTCOME = "order_outcome"
    PURCHASE_LIMIT = "purchase_limit"


@dataclass(frozen=True)
class BuyerDecision:
    """Proposta aceita para um comprador e uma observação."""

    action: BuyerAction
    quantity: int
    signal: BuyerSignal
    justification: str
    related_order_id: str | None


@dataclass(frozen=True)
class PurchaseLimits:
    """Quantidades disponíveis sob cada restrição observada pelo comprador."""

    available_stock: int
    remaining_quota: int
    remaining_demand: int
    affordable_quantity: int | None
    proposal_limit: int | None

    @property
    def maximum(self) -> int:
        """Encontre a menor das margens aplicáveis à próxima proposta."""
        limits = (
            self.available_stock, self.remaining_quota, self.remaining_demand,
            self.affordable_quantity, self.proposal_limit,
        )
        return max(0, min(value for value in limits if value is not None))


def purchase_limits(observation: BuyerObservation) -> PurchaseLimits:
    """Calcule cada margem com os pedidos e recursos próprios observados."""
    sale = observation.sale
    confirmed = sum(
        order.quantity for order in observation.orders
        if order.status is OrderStatus.CONFIRMED
    )
    reserved = sum(
        order.quantity for order in observation.orders
        if order.status is OrderStatus.AWAITING_VERIFICATION
    )
    affordable = None
    if sale.price_cents:
        affordable = max(
            0, observation.remaining_budget_cents // sale.price_cents - reserved,
        )
    return PurchaseLimits(
        available_stock=max(0, sale.available_quantity),
        remaining_quota=max(0, sale.account_limit - confirmed - reserved),
        remaining_demand=max(
            0, observation.requested_quantity - confirmed - reserved,
        ),
        affordable_quantity=affordable,
        proposal_limit=observation.max_units_per_proposal,
    )


def purchase_ceiling(observation: BuyerObservation) -> int:
    """Calcule o máximo que o comprador pode propor na rodada."""
    return purchase_limits(observation).maximum


def validate_buyer_decision(
    observation: BuyerObservation, *, action: str, quantity: int,
    signal: str, justification: str, related_order_id: str | None = None,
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
    if buyer_signal is BuyerSignal.POLICY_CHANGE and (
        observation.previous_round is None
        or observation.previous_round.policy == observation.current_policy
    ):
        raise ValueError("A observação não registra mudança de política.")

    if (
        related_order_id is not None
        and buyer_signal is not BuyerSignal.ORDER_OUTCOME
    ):
        raise ValueError("Informe um ID de pedido apenas com order_outcome.")
    if buyer_signal is BuyerSignal.ORDER_OUTCOME and not any(
        order.order_id == related_order_id for order in observation.orders
    ):
        raise ValueError("Cite o ID de um pedido próprio da observação.")
    if buyer_signal is BuyerSignal.LAST_ORDER:
        if not observation.orders:
            raise ValueError("Ainda não há pedido próprio para citar.")
        related_order_id = observation.orders[0].order_id

    return BuyerDecision(
        buyer_action, quantity, buyer_signal, reason, related_order_id,
    )
