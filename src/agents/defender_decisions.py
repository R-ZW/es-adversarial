"""Sinais observáveis e propostas de política do Defensor."""

from collections import Counter
from dataclasses import dataclass
from enum import StrEnum

from scalper_obliterator_3000.domain.models import OrderStatus, ReviewDecision

from .observations import DefenderObservation
from .scenarios import CheckoutPolicy


class DefenderSignal(StrEnum):
    """Indicadores que o Defensor pode citar na justificativa."""

    CONCENTRATION = "concentration"
    NETWORK_REVIEWS = "network_reviews"
    APPROVED_APPEALS = "approved_appeals"
    VERIFICATION_COST = "verification_cost"
    STOCK = "stock"


@dataclass(frozen=True)
class DefenderIndicators:
    """Resumo dos pedidos e revisões visíveis ao Defensor."""

    confirmed_quantity: int
    largest_participant_quantity: int
    review_count: int
    pending_review_count: int
    approved_appeal_count: int


@dataclass(frozen=True)
class DefenderDecision:
    """Política proposta e evidência declarada pelo Defensor."""

    policy: CheckoutPolicy
    signal: DefenderSignal
    justification: str


def summarize_indicators(
    observation: DefenderObservation,
) -> DefenderIndicators:
    """Calcule os indicadores a partir dos pedidos observados."""
    quantities: Counter[str] = Counter()
    reviews = []
    for order in observation.orders:
        if order.outcome.status is OrderStatus.CONFIRMED:
            quantities[order.participant_id] += order.outcome.quantity
        if order.review is not None:
            reviews.append(order.review)

    return DefenderIndicators(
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
    )


def validate_defender_decision(
    *, policy: str, signal: str, justification: str,
) -> DefenderDecision:
    """Aceite uma proposta de política e sinal suportados pela simulação."""
    try:
        target_policy = CheckoutPolicy(policy)
        defender_signal = DefenderSignal(signal)
    except ValueError as error:
        raise ValueError(
            "Escolha uma política D1–D3 e um sinal válido."
        ) from error

    if not isinstance(justification, str):
        raise ValueError("Informe a justificativa como texto.")
    reason = justification.strip()
    if not reason or len(reason) > 200 or len(reason.splitlines()) != 1:
        raise ValueError("Escreva uma justificativa de até 200 caracteres.")
    return DefenderDecision(target_policy, defender_signal, reason)
