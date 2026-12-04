"""Exportação dos resultados e medidas do experimento fictício."""

import re
from collections.abc import Mapping
from typing import Any, TypedDict

from scalper_obliterator_3000.domain.models import OrderStatus, ReviewDecision

from .catalog import read_catalog
from .defender_decisions import defender_signal_order_ids
from .experiment import (
    ExperimentRun,
    PurchaseRecord,
    RoundPhase,
    RoundRecord,
    read_history,
)

PUBLIC_SALE_FIELDS = (
    "price_cents", "initial_capacity", "available_quantity", "account_limit",
    "network_review_enabled", "holder_verification_required",
)
OUTCOME_FIELDS = ("order_id", "quantity", "status", "refusal_reason")
DEFENDER_COUNT_FIELDS = (
    "confirmed_quantity", "largest_participant_quantity", "review_count",
    "pending_review_count", "approved_appeal_count", "order_count",
    "verification_count", "verification_refusal_count",
    "simultaneous_network_groups",
)
PRIVATE_TEXT = re.compile(
    r"https?://\S+|\b[\w.+-]+@[\w.-]+\.[a-z]{2,}"
    r"|\b(?:gsk_|sk[-_]|ghp_|github_pat_|Bearer\s+)\S+"
    r"|\b(?:\d{3}\.\d{3}\.\d{3}-\d{2}|\d{11})\b"
    r"|\b(?:\d{1,3}\.){3}\d{1,3}\b",
    re.IGNORECASE,
)


class Ratio(TypedDict):
    """Contagem, base da comparação e proporção quando há amostra."""

    numerator: int
    denominator: int
    ratio: float | None


def build_evidence(run: ExperimentRun) -> dict[str, object]:
    """Calcule as medidas e exporte os registros permitidos."""
    history = read_history(run)
    completed = [row for row in history if row["phase"] == RoundPhase.COMPLETE]
    event, = read_catalog(run.session.repository.database_path)
    config = run.session.config
    coordinated = {
        item.account_id: item.evaluation.coordinated
        for item in run.session.participants
    }
    return {
        "schema_version": 1,
        "run_id": run.session.id,
        "config": {
            "scenario": config.scenario,
            "seed": config.seed,
            "initial_policy": config.initial_policy,
            "initial_stock": config.initial_stock,
            "round_limit": run.round_limit,
            "price_cents": event.price_cents,
            "account_limit": event.account_limit,
        },
        "model_ids": sorted({
            _public_text(agent["model_id"], event.name)
            for row in history for agent in (row["buyer"], row["defender"])
            if agent is not None
        }),
        "evaluation_labels": {
            item.account_id: {
                "coordinated": item.evaluation.coordinated,
                "t1_profile": item.evaluation.t1_profile,
            }
            for item in run.session.participants
        },
        "completed_rounds": [row["number"] for row in completed],
        "metrics": _measures(completed, coordinated),
        "policy_changes": _policy_changes(completed, event.name),
        "buyer_changes": _buyer_changes(completed, event.name),
        "rounds": [_round_trace(row, event.name) for row in history],
    }


def _ratio(numerator: int, denominator: int) -> Ratio:
    """Marque a razão como ausente quando o denominador for zero."""
    return Ratio(
        numerator=numerator, denominator=denominator,
        ratio=numerator / denominator if denominator else None,
    )


def _measures(
    completed: list[RoundRecord], coordinated: dict[str, bool],
) -> dict[str, Ratio]:
    """Meça concentração, retenção, reversão de revisão e verificações."""
    orders = [
        order for row in completed for order in row["purchases"].values()
    ]
    confirmed = [o for o in orders if o["status"] == OrderStatus.CONFIRMED]
    legitimate = [o for o in orders if not coordinated[o["participant_id"]]]
    decided = [
        (o, o["review"]) for o in orders
        if o["review"] and o["review"]["decision"] is not None
    ]
    return {
        "coordinated_confirmed_units": _ratio(
            sum(o["quantity"] for o in confirmed
                if coordinated[o["participant_id"]]),
            sum(o["quantity"] for o in confirmed),
        ),
        "held_legitimate_orders": _ratio(
            sum(o["review"] is not None for o in legitimate), len(legitimate),
        ),
        "reversed_reviews": _ratio(
            sum(review["appealed"] is True
                and review["decision"] == ReviewDecision.APPROVE
                and order["status"] == OrderStatus.CONFIRMED
                for order, review in decided),
            len(decided),
        ),
        "required_verifications": _ratio(
            sum(o["initial_status"] == OrderStatus.AWAITING_VERIFICATION
                for o in orders),
            len(orders),
        ),
    }


def _select(
    source: Mapping[str, Any], fields: tuple[str, ...],
) -> dict[str, Any]:
    """Copie somente os campos autorizados para a evidência."""
    return {name: source[name] for name in fields}


def _public_text(value: str, event_name: str) -> str:
    """Remova nomes de evento e padrões privados de campos textuais."""
    text = re.sub(
        rf"(?<!\w){re.escape(event_name)}(?!\w)", "[evento]", value,
        flags=re.IGNORECASE,
    )
    return PRIVATE_TEXT.sub("[dado omitido]", text)


def _decision_trace(
    source: dict[str, Any], event_name: str, fields: tuple[str, ...],
) -> dict[str, Any]:
    """Guarde a escolha estruturada e a justificativa pública filtrada."""
    return {
        **_select(source, (*fields, "signal")),
        "justification": _public_text(source["justification"], event_name),
    }


def _buyer_trace(record: dict[str, Any], event_name: str) -> dict[str, object]:
    """Guarde apenas os dados da observação e da decisão de compra."""
    observation = record["observation"]
    context = _select(
        observation, ("requested_quantity", "remaining_budget_cents"),
    )
    if observation.get("max_units_per_proposal") is not None:
        context["max_units_per_proposal"] = observation["max_units_per_proposal"]
    if "current_policy" in observation:
        previous = observation["previous_round"]
        context["current_policy"] = observation["current_policy"]
        context["previous_round"] = _select(previous, (
            "number", "policy", "available_quantity", "remaining_budget_cents",
        )) if previous is not None else None
    return {
        "model_id": _public_text(record["model_id"], event_name),
        "observation": {
            "sale": _select(observation["sale"], PUBLIC_SALE_FIELDS),
            "orders": [
                {
                    **_select(order, OUTCOME_FIELDS),
                    **{
                        field: order[field]
                        for field in (
                            "review_required", "verification_required",
                        )
                        if field in order
                    },
                }
                for order in observation["orders"]
            ],
            **context,
        },
        "max_purchase_quantity": record["max_purchase_quantity"],
        "decision": _decision_trace(
            record["decision"], event_name,
            ("action", "quantity", "related_order_id"),
        ),
    }


def _defender_trace(
    record: dict[str, Any], event_name: str,
) -> dict[str, object]:
    """Guarde a projeção administrativa e os indicadores citados."""
    observation = record["observation"]
    counts = record["indicators"]
    indicators = {
        field: counts[field] for field in DEFENDER_COUNT_FIELDS if field in counts
    }
    context = observation.get("round_context")
    observation_context = {}
    if context is not None:
        observation_context["round_context"] = _select(context, (
            "order_ids", "verification_count", "simultaneous_network_groups",
        ))
        indicators["round_counts"] = _select(
            counts["round_counts"], DEFENDER_COUNT_FIELDS,
        )
    return {
        "model_id": _public_text(record["model_id"], event_name),
        "current_policy": record["current_policy"],
        "observation": {
            "sale": _select(observation["sale"], PUBLIC_SALE_FIELDS),
            **_select(observation, (
                "reserved_quantity", "sold_quantity", "verification_count",
            )),
            "orders": [
                {
                    "participant_id": item["participant_id"],
                    "outcome": _select(item["outcome"], OUTCOME_FIELDS),
                    "review": _select(item["review"], (
                        "matching_order_id", "has_appeal", "decision",
                    )) if item["review"] else None,
                }
                for item in observation["orders"]
            ],
            **observation_context,
        },
        "indicators": indicators,
        "decision": _defender_decision_trace(record["decision"], event_name),
    }


def _defender_decision_trace(
    decision: dict[str, Any], event_name: str,
) -> dict[str, Any]:
    """Exporte a política e, quando registrado, o recorte citado."""
    trace = _decision_trace(decision, event_name, ("policy",))
    if decision.get("signal_scope") is not None:
        trace["signal_scope"] = decision["signal_scope"]
        trace["observed_values"] = decision["observed_values"]
    return trace


def _purchase_trace(order: PurchaseRecord) -> dict[str, object]:
    """Guarde o desfecho sem dados de conta, documento ou rede."""
    review = order["review"]
    return {
        **_select(order, (
            "participant_id", "role", "quantity", "initial_status", "status",
            "refusal_reason",
        )),
        "review": _select(review, (
            "matching_order_id", "appealed", "decision",
        )) if review else None,
    }


def _round_trace(row: RoundRecord, event_name: str) -> dict[str, object]:
    """Selecione o registro por rodada, incluindo etapas ainda pendentes."""
    buyer = row["buyer"]
    defender = row["defender"]
    return {
        **_select(row, (
            "number", "simulated_at", "phase", "policy", "next_policy",
            "available_before", "available_after",
        )),
        "buyer": _buyer_trace(buyer, event_name) if buyer else None,
        "purchases": {
            order_id: _purchase_trace(order)
            for order_id, order in row["purchases"].items()
        },
        "defender": (
            _defender_trace(defender, event_name) if defender else None
        ),
    }


def _policy_changes(
    completed: list[RoundRecord], event_name: str,
) -> list[dict[str, object]]:
    """Vincule políticas que mudaram à observação e à rodada que as aplicou."""
    changes = []
    for observed, following in zip(completed, completed[1:]):
        record = observed["defender"]
        if record is None or observed["policy"] == following["policy"]:
            continue
        if (following["number"] != observed["number"] + 1
                or following["policy"] != observed["next_policy"]):
            continue
        decision = record["decision"]
        if decision["policy"] != following["policy"]:
            continue
        purchases = following["purchases"].values()
        changes.append({
            "observed_round": observed["number"],
            "applied_round": following["number"],
            "previous_policy": observed["policy"],
            "decision": _defender_decision_trace(decision, event_name),
            "observation_evidence": _signal_values(record),
            "evidence_order_ids": list(defender_signal_order_ids(record)),
            "available_before_application": following["available_before"],
            "available_after_round": following["available_after"],
            "orders_in_applied_round": len(purchases),
            "reviews_in_applied_round": sum(
                order["review"] is not None for order in purchases
            ),
            "verifications_in_applied_round": sum(
                order["initial_status"] == OrderStatus.AWAITING_VERIFICATION
                for order in purchases
            ),
        })
    return changes


def _signal_values(record: dict[str, Any]) -> dict[str, int]:
    """Recupere da observação os valores associados ao sinal citado."""
    if record["decision"].get("observed_values") is not None:
        return record["decision"]["observed_values"]
    observation = record["observation"]
    indicators = record["indicators"]
    values = {
        "concentration": _select(indicators, (
            "largest_participant_quantity", "confirmed_quantity",
        )),
        "network_reviews": _select(indicators, (
            "review_count", "pending_review_count",
        )),
        "approved_appeals": _select(indicators, (
            "approved_appeal_count", "review_count",
        )),
        "verification_cost": _select(observation, (
            "verification_count", "reserved_quantity",
        )),
        "stock": _select(observation["sale"], ("available_quantity",)),
    }
    return values[record["decision"]["signal"]]


def _buyer_changes(
    completed: list[RoundRecord], event_name: str,
) -> list[dict[str, object]]:
    """Registre mudanças de ação ou quantidade entre rodadas consecutivas."""
    changes = []
    for previous, current in zip(completed, completed[1:]):
        if current["number"] != previous["number"] + 1:
            continue
        before, after = previous["buyer"], current["buyer"]
        if before is None or after is None:
            continue
        fields = ("action", "quantity")
        old_action = _select(before["decision"], fields)
        if old_action == _select(after["decision"], fields):
            continue
        changes.append({
            "previous_round": previous["number"],
            "decision_round": current["number"],
            "previous_action": old_action,
            "decision": _decision_trace(
                after["decision"], event_name, (*fields, "related_order_id"),
            ),
            "remaining_budget_cents": (
                after["observation"]["remaining_budget_cents"]
            ),
            "max_purchase_quantity": after["max_purchase_quantity"],
        })
    return changes
