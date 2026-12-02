"""Textos dos sinais usados pelos agentes e seus vínculos com pedidos."""

from dataclasses import dataclass
from typing import Any

from agents.experiment import RoundPhase

from ...domain.models import OrderStatus, RefusalReason, ReviewDecision
from ..formatting import format_reais

PHASE_LABELS = {
    RoundPhase.BUYER: "Decisão do Revendedor pendente",
    RoundPhase.CHECKOUT: "Checkout pendente",
    RoundPhase.DEFENDER: "Decisão do Defensor pendente",
    RoundPhase.APPLY_POLICY: "Aplicação da política pendente",
    RoundPhase.COMPLETE: "Concluída",
}
ORDER_LABELS = {
    OrderStatus.CONFIRMED: "Confirmado",
    OrderStatus.REFUSED: "Recusado",
    OrderStatus.AWAITING_VERIFICATION: "Aguardando verificação",
    OrderStatus.IN_REVIEW: "Em revisão",
}
REFUSAL_LABELS = {
    RefusalReason.ACCOUNT_LIMIT: "Cota por conta atingida",
    RefusalReason.HOLDER_LIMIT: "Cota por titular atingida",
    RefusalReason.INSUFFICIENT_STOCK: "Estoque insuficiente",
    RefusalReason.REVIEW_REJECTED: "Recusado na revisão",
    RefusalReason.VERIFICATION_FAILED: "Falha na verificação",
    RefusalReason.RESERVATION_EXPIRED: "Reserva expirada",
}


@dataclass(frozen=True)
class SignalEvidence:
    """Apresente o valor do sinal citado e os pedidos relacionados."""

    text: str
    order_ids: tuple[str, ...] = ()


def buyer_evidence(record: dict[str, Any]) -> SignalEvidence:
    """Relacione o sinal do Revendedor à observação gravada."""
    observation = record["observation"]
    sale = observation["sale"]
    decision = record["decision"]
    budget = format_reais(observation["remaining_budget_cents"])
    stock = sale["available_quantity"]
    summary = {
        "stock": f"Estoque disponível na consulta: {stock}.",
        "budget": f"Orçamento disponível na consulta: {budget}.",
        "quota": f"Cota pública: {sale['account_limit']}. "
        f"Máximo para esta proposta: {record['max_purchase_quantity']}.",
        "demand": f"Demanda da conta: {observation['requested_quantity']}.",
        "last_order": "Resultado do último pedido próprio observado.",
    }
    order_id = decision.get("related_order_id")
    return SignalEvidence(
        summary.get(decision["signal"], "Sinal registrado na decisão."),
        (order_id,) if order_id else (),
    )


def defender_evidence(record: dict[str, Any]) -> SignalEvidence:
    """Relacione a política proposta aos indicadores lidos pelo Defensor."""
    indicators = record["indicators"]
    observation = record["observation"]
    signal = record["decision"]["signal"]
    review_orders = [item for item in observation["orders"] if item["review"]]
    summary = {
        "concentration": f"Maior participante: "
        f"{indicators['largest_participant_quantity']} de "
        f"{indicators['confirmed_quantity']} unidades confirmadas.",
        "network_reviews": f"Revisões por rede: {indicators['review_count']}. "
        f"Pendentes: {indicators['pending_review_count']}.",
        "approved_appeals": f"Contestações aprovadas: "
        f"{indicators['approved_appeal_count']}. "
        f"Total de revisões: {indicators['review_count']}.",
        "verification_cost": f"Verificações exigidas: "
        f"{observation['verification_count']}. "
        f"Ingressos reservados: {observation['reserved_quantity']}.",
        "stock": f"Estoque restante na consulta: "
        f"{observation['sale']['available_quantity']}.",
    }
    if signal == "approved_appeals":
        review_orders = [
            item for item in review_orders
            if item["review"]["has_appeal"]
            and item["review"]["decision"] == ReviewDecision.APPROVE
        ]
    related = (
        tuple(item["outcome"]["order_id"] for item in review_orders)
        if signal in ("approved_appeals", "network_reviews") else ()
    )
    return SignalEvidence(
        summary.get(signal, "Sinal registrado na decisão."), related,
    )
