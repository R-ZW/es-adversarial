"""Textos dos sinais usados pelos agentes e seus vínculos com pedidos."""

from dataclasses import dataclass
from typing import Any

from agents.defender_decisions import defender_signal_order_ids
from agents.experiment import RoundPhase

from ...domain.models import OrderStatus, RefusalReason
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

DEFENDER_VALUE_LABELS = {
    "order_count": "pedidos",
    "largest_participant_quantity": "ingressos com o maior comprador",
    "confirmed_quantity": "ingressos confirmados",
    "review_count": "revisões",
    "pending_review_count": "revisões pendentes",
    "approved_appeal_count": "contestações aprovadas",
    "verification_count": "verificações exigidas",
    "verification_refusal_count": "verificações recusadas",
    "simultaneous_network_groups": "grupos simultâneos por rede",
    "available_quantity": "ingressos disponíveis",
    "reserved_quantity": "ingressos reservados na observação",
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
    signal = decision["signal"]
    order_id = decision.get("related_order_id")
    if signal == "purchase_limit":
        return SignalEvidence(
            f"Máximo para esta proposta: {record['max_purchase_quantity']}.",
        )
    if signal == "policy":
        return SignalEvidence(
            f"Política vigente: {observation['current_policy']}.",
        )
    if signal == "policy_change":
        previous = observation["previous_round"]["policy"]
        current = observation["current_policy"]
        return SignalEvidence(f"Política mudou de {previous} para {current}.")
    if signal == "order_outcome":
        order = next(
            item for item in observation["orders"]
            if item["order_id"] == order_id
        )
        return SignalEvidence(
            f"Situação do pedido próprio: {ORDER_LABELS[order['status']]}.",
            (order["order_id"],),
        )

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
    return SignalEvidence(
        summary.get(signal, "Sinal registrado na decisão."),
        (order_id,) if order_id else (),
    )


def defender_evidence(record: dict[str, Any]) -> SignalEvidence:
    """Relacione a política proposta aos indicadores lidos pelo Defensor."""
    indicators = record["indicators"]
    observation = record["observation"]
    decision = record["decision"]
    signal = decision["signal"]
    if signal == "fixed_policy":
        return SignalEvidence(
            f"Política inicial configurada: {decision['policy']}.",
        )
    related = defender_signal_order_ids(record)
    values = decision.get("observed_values")
    if values is not None:
        scope = (
            "Na rodada" if decision["signal_scope"] == "round"
            else "No acumulado"
        )
        if signal == "stock":
            scope = "Na observação"
        description = " · ".join(
            f"{DEFENDER_VALUE_LABELS[key]} {value}"
            for key, value in values.items()
        )
        return SignalEvidence(f"{scope} · {description}.", related)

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
    return SignalEvidence(
        summary.get(signal, "Sinal registrado na decisão."), related,
    )
