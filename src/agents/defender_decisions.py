"""Sinais observáveis e propostas de política do Defensor."""

from collections import Counter
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from enum import StrEnum
from typing import Any

from scalper_obliterator_3000.domain.models import (
    OrderStatus,
    RefusalReason,
    ReviewDecision,
)

from .observations import DefenderObservation, DefenderOrder
from .scenarios import CheckoutPolicy


class DefenderSignal(StrEnum):
    """Indicadores que o Defensor pode citar na justificativa."""

    CONCENTRATION = "concentration"
    NETWORK_REVIEWS = "network_reviews"
    APPROVED_APPEALS = "approved_appeals"
    VERIFICATION_COST = "verification_cost"
    VERIFICATION_REFUSALS = "verification_refusals"
    SIMULTANEITY = "simultaneity"
    ORDER_VOLUME = "order_volume"
    STOCK = "stock"
    FIXED_POLICY = "fixed_policy"


class DefenderSignalScope(StrEnum):
    """Recortes dos indicadores que sustentam uma proposta defensiva."""

    CUMULATIVE = "cumulative"
    ROUND = "round"


@dataclass(frozen=True)
class DefenderCounts:
    """Totais operacionais para um conjunto de pedidos observados."""

    confirmed_quantity: int
    largest_participant_quantity: int
    review_count: int
    pending_review_count: int
    approved_appeal_count: int
    order_count: int
    verification_count: int
    verification_refusal_count: int
    simultaneous_network_groups: int | None


@dataclass(frozen=True)
class DefenderIndicators(DefenderCounts):
    """Totais da venda e os indicadores dos pedidos da rodada atual."""

    round_counts: DefenderCounts | None = None


@dataclass(frozen=True)
class DefenderDecision:
    """Política proposta e evidência declarada pelo Defensor."""

    policy: CheckoutPolicy
    signal: DefenderSignal
    justification: str
    signal_scope: DefenderSignalScope | None = None
    observed_values: dict[str, int | str] | None = None


def summarize_indicators(
    observation: DefenderObservation,
) -> DefenderIndicators:
    """Calcule os indicadores a partir dos pedidos observados."""
    cumulative = _count_orders(
        observation.orders, observation.verification_count,
        observation.simultaneous_network_groups,
    )
    round_counts = None
    context = observation.round_context
    if context is not None:
        order_ids = set(context.order_ids)
        round_counts = _count_orders(
            [
                order for order in observation.orders
                if order.outcome.order_id in order_ids
            ],
            context.verification_count,
            context.simultaneous_network_groups,
        )
    return DefenderIndicators(**asdict(cumulative), round_counts=round_counts)


def _count_orders(
    orders: Sequence[DefenderOrder], verification_count: int,
    simultaneous_network_groups: int | None,
) -> DefenderCounts:
    """Resuma concentração, revisões e verificações no recorte informado."""
    quantities: Counter[str] = Counter()
    reviews = []
    for order in orders:
        if order.outcome.status is OrderStatus.CONFIRMED:
            quantities[order.participant_id] += order.outcome.quantity
        if order.review is not None:
            reviews.append(order.review)

    return DefenderCounts(
        confirmed_quantity=quantities.total(),
        largest_participant_quantity=max(quantities.values(), default=0),
        review_count=len(reviews),
        pending_review_count=sum(
            review.decision is None for review in reviews
        ),
        approved_appeal_count=sum(
            review.has_appeal and review.decision is ReviewDecision.APPROVE
            for review in reviews
        ),
        order_count=len(orders),
        verification_count=verification_count,
        verification_refusal_count=sum(
            order.outcome.refusal_reason == RefusalReason.VERIFICATION_FAILED
            for order in orders
        ),
        simultaneous_network_groups=simultaneous_network_groups,
    )


def validate_defender_decision(
    *, observation: DefenderObservation, policy: str,
    signal: str, justification: str,
    signal_scope: str = DefenderSignalScope.CUMULATIVE,
    indicators: DefenderIndicators | None = None,
) -> DefenderDecision:
    """Aceite uma proposta de política e sinal suportados pela simulação."""
    try:
        target_policy = CheckoutPolicy(policy)
        defender_signal = DefenderSignal(signal)
        scope = DefenderSignalScope(signal_scope)
    except ValueError as error:
        raise ValueError(
            "Escolha uma política D1–D3, um sinal e um recorte válidos."
        ) from error

    if not isinstance(justification, str):
        raise ValueError("Informe a justificativa como texto.")
    reason = justification.strip()
    if not reason or len(reason) > 200 or len(reason.splitlines()) != 1:
        raise ValueError("Escreva uma justificativa de até 200 caracteres.")
    if indicators is None:
        indicators = summarize_indicators(observation)
    counts = (
        indicators.round_counts
        if scope is DefenderSignalScope.ROUND else indicators
    )
    if counts is None:
        raise ValueError("Os indicadores da rodada estão indisponíveis.")
    values = _observed_values(defender_signal, counts, observation)
    return DefenderDecision(target_policy, defender_signal, reason, scope, values)


def _observed_values(
    signal: DefenderSignal, counts: DefenderCounts,
    observation: DefenderObservation,
) -> dict[str, int]:
    """Associe o sinal declarado a dados disponíveis do recorte."""
    if signal is DefenderSignal.STOCK:
        return {"available_quantity": observation.sale.available_quantity}
    if signal is DefenderSignal.ORDER_VOLUME:
        return {"order_count": counts.order_count}
    if signal is DefenderSignal.CONCENTRATION and counts.confirmed_quantity:
        return {
            "largest_participant_quantity": counts.largest_participant_quantity,
            "confirmed_quantity": counts.confirmed_quantity,
        }
    if signal is DefenderSignal.NETWORK_REVIEWS and counts.review_count:
        return {
            "review_count": counts.review_count,
            "pending_review_count": counts.pending_review_count,
        }
    if signal is DefenderSignal.APPROVED_APPEALS and counts.approved_appeal_count:
        return {
            "approved_appeal_count": counts.approved_appeal_count,
            "review_count": counts.review_count,
        }
    if signal is DefenderSignal.VERIFICATION_COST and counts.verification_count:
        return {
            "verification_count": counts.verification_count,
            "reserved_quantity": observation.reserved_quantity,
        }
    if (
        signal is DefenderSignal.VERIFICATION_REFUSALS
        and counts.verification_refusal_count
    ):
        return {"verification_refusal_count": counts.verification_refusal_count}
    if (
        signal is DefenderSignal.SIMULTANEITY
        and counts.simultaneous_network_groups
    ):
        return {"simultaneous_network_groups": counts.simultaneous_network_groups}
    raise ValueError("O sinal citado não tem ocorrência no recorte escolhido.")


def defender_signal_order_ids(record: dict[str, Any]) -> tuple[str, ...]:
    """Recupere os pedidos próprios da venda que sustentam o sinal citado."""
    decision = record["decision"]
    signal = decision["signal"]
    observation = record["observation"]
    orders = observation["orders"]
    if decision.get("signal_scope") == DefenderSignalScope.ROUND:
        current = set(observation["round_context"]["order_ids"])
        orders = [
            item for item in orders if item["outcome"]["order_id"] in current
        ]
    if signal == DefenderSignal.VERIFICATION_REFUSALS:
        return tuple(
            item["outcome"]["order_id"] for item in orders
            if item["outcome"]["refusal_reason"]
            == RefusalReason.VERIFICATION_FAILED
        )
    if signal in (DefenderSignal.NETWORK_REVIEWS, DefenderSignal.APPROVED_APPEALS):
        return tuple(
            item["outcome"]["order_id"] for item in orders
            if item["review"] and (
                signal == DefenderSignal.NETWORK_REVIEWS or (
                    item["review"]["has_appeal"]
                    and item["review"]["decision"] == ReviewDecision.APPROVE
                )
            )
        )
    return ()
