"""Exportação dos resultados e medidas do experimento fictício."""

import re
from collections import Counter
from collections.abc import Mapping, Sequence
from typing import Any, TypedDict

from scalper_obliterator_3000.domain.models import (
    OrderStatus,
    RefusalReason,
    ReviewDecision,
)

from .catalog import read_catalog
from .defender_decisions import defender_signal_order_ids
from .experiment import (
    ExperimentRun,
    PurchaseRecord,
    RoundPhase,
    RoundRecord,
    read_history,
)
from .round_history import checkout_summary, compare_rounds, own_order_outcomes

PUBLIC_SALE_FIELDS = (
    "price_cents", "initial_capacity", "available_quantity", "account_limit",
    "network_review_enabled", "holder_verification_required",
)
OUTCOME_FIELDS = ("order_id", "quantity", "status", "refusal_reason")
BUYER_ORDER_STAGES = ("review_required", "verification_required")
PURCHASE_LIMIT_FIELDS = (
    "available_stock", "remaining_quota", "remaining_demand",
    "affordable_quantity", "proposal_limit",
)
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


class RefusalMetrics(TypedDict):
    """Frequência de recusas no checkout e distribuição dos motivos."""

    all_orders: Ratio
    legitimate_orders: Ratio
    by_reason: dict[str, Ratio]


class OutcomeMetrics(TypedDict):
    """Medidas independentes de distribuição, atrito e pagamento fictício."""

    confirmed_tickets: dict[str, Ratio]
    reviews: dict[str, Ratio]
    verifications: dict[str, Ratio]
    refusals: RefusalMetrics
    payment: dict[str, Ratio]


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
    price_cents = event.price_cents
    buyer_budget_cents = run.session.buyer.scenario_input.budget_cents
    outcomes = summarize_outcomes(
        [order for row in completed for order in row["purchases"].values()],
        coordinated, price_cents=price_cents,
        buyer_budget_cents=buyer_budget_cents,
    )
    indexed = {row["number"]: row for row in history}
    rounds = []
    for row in history:
        trace = _round_trace(row, event.name)
        trace["decision_chain"] = round_decision_chain(
            row, event.name,
            previous=indexed.get(row["number"] - 1),
            following=indexed.get(row["number"] + 1),
        )
        trace["outcome_metrics"] = (
            summarize_outcomes(
                tuple(row["purchases"].values()), coordinated,
                price_cents=price_cents, buyer_budget_cents=buyer_budget_cents,
            )
            if row["phase"] == RoundPhase.COMPLETE else None
        )
        rounds.append(trace)
    return {
        "schema_version": 2,
        "run_id": run.session.id,
        "config": {
            "scenario": config.scenario,
            "seed": config.seed,
            "initial_policy": config.initial_policy,
            "initial_stock": config.initial_stock,
            "control": config.control,
            "round_limit": run.round_limit,
            "price_cents": event.price_cents,
            "account_limit": event.account_limit,
        },
        "model_ids": sorted({
            _public_text(agent["model_id"], event.name)
            for row in history for agent in (row["buyer"], row["defender"])
            if agent is not None and agent["model_id"] is not None
        }),
        "evaluation_labels": {
            item.account_id: {
                "coordinated": item.evaluation.coordinated,
                "t1_profile": item.evaluation.t1_profile,
            }
            for item in run.session.participants
        },
        "completed_rounds": [row["number"] for row in completed],
        "metrics": {
            "coordinated_confirmed_units": (
                outcomes["confirmed_tickets"]["coordinated_share"]
            ),
            "held_legitimate_orders": outcomes["reviews"]["legitimate_held"],
            "reversed_reviews": outcomes["reviews"]["reversed"],
            "required_verifications": outcomes["verifications"]["required"],
        },
        "outcome_metrics": outcomes,
        "policy_changes": _policy_changes(completed, event.name),
        "buyer_changes": _buyer_changes(completed, event.name),
        "rounds": rounds,
    }


def _ratio(numerator: int, denominator: int) -> Ratio:
    """Marque a razão como ausente quando o denominador for zero."""
    return Ratio(
        numerator=numerator, denominator=denominator,
        ratio=numerator / denominator if denominator else None,
    )


def summarize_outcomes(
    orders: Sequence[PurchaseRecord], coordinated: Mapping[str, bool], *,
    price_cents: int, buyer_budget_cents: int,
) -> OutcomeMetrics:
    """Meça desfechos de checkout sem somar grandezas de naturezas distintas."""
    confirmed = [
        order for order in orders if order["status"] == OrderStatus.CONFIRMED
    ]
    legitimate = [
        order for order in orders if not coordinated[order["participant_id"]]
    ]
    reviews = [
        (order, review) for order in orders
        if (review := order["review"]) is not None
    ]
    decided = [
        (order, review)
        for order, review in reviews if review["decision"] is not None
    ]
    verifications = [
        order for order in orders
        if order["initial_status"] == OrderStatus.AWAITING_VERIFICATION
    ]
    refused = [
        order for order in orders if order["status"] == OrderStatus.REFUSED
    ]
    refusal_counts = Counter(order["refusal_reason"] for order in refused)
    reasons = {
        reason.value: _ratio(refusal_counts[reason], len(refused))
        for reason in RefusalReason
    }
    unrecorded = sum(
        count for reason, count in refusal_counts.items()
        if reason not in reasons
    )
    if unrecorded:
        reasons["unrecorded_reason"] = _ratio(unrecorded, len(refused))
    issued = sum(order["quantity"] for order in confirmed)
    coordinated_units = sum(
        order["quantity"]
        for order in confirmed if coordinated[order["participant_id"]]
    )
    buyer_units = sum(
        order["quantity"] for order in confirmed if order["role"] == "buyer"
    )
    return {
        "confirmed_tickets": {
            "issued_units": _ratio(
                issued, sum(order["quantity"] for order in orders),
            ),
            "coordinated_share": _ratio(coordinated_units, issued),
            "legitimate_share": _ratio(issued - coordinated_units, issued),
            "buyer_share": _ratio(buyer_units, issued),
        },
        "reviews": {
            "applied": _ratio(len(reviews), len(orders)),
            "legitimate_held": _ratio(
                sum(order["review"] is not None for order in legitimate),
                len(legitimate),
            ),
            "appeals_submitted": _ratio(
                sum(review["appealed"] is True for _, review in reviews),
                len(reviews),
            ),
            "reversed": _ratio(
                sum(
                    review["appealed"] is True
                    and review["decision"] == ReviewDecision.APPROVE
                    and order["status"] == OrderStatus.CONFIRMED
                    for order, review in decided
                ),
                len(decided),
            ),
        },
        "verifications": {
            "required": _ratio(len(verifications), len(orders)),
            "legitimate_required": _ratio(
                sum(
                    not coordinated[order["participant_id"]]
                    for order in verifications
                ),
                len(legitimate),
            ),
            "failed": _ratio(
                sum(
                    order["refusal_reason"] == RefusalReason.VERIFICATION_FAILED
                    for order in verifications
                ),
                len(verifications),
            ),
        },
        "refusals": {
            "all_orders": _ratio(len(refused), len(orders)),
            "legitimate_orders": _ratio(
                sum(order["status"] == OrderStatus.REFUSED for order in legitimate),
                len(legitimate),
            ),
            "by_reason": reasons,
        },
        "payment": {
            "buyer_budget_used": _ratio(
                buyer_units * price_cents, buyer_budget_cents,
            ),
        },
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


def _proposal_origin(record: dict[str, Any], event_name: str) -> dict[str, object]:
    """Identifique a origem e o modelo, quando a decisão usar um."""
    model_id = record["model_id"]
    origin = {
        "model_id": (
            _public_text(model_id, event_name) if model_id is not None else None
        ),
    }
    if "source" in record:
        origin["source"] = record["source"]
    return origin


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
    trace = {
        **_proposal_origin(record, event_name),
        "observation": {
            "sale": _select(observation["sale"], PUBLIC_SALE_FIELDS),
            "orders": [
                {
                    **_select(order, OUTCOME_FIELDS),
                    **{
                        field: order[field]
                        for field in BUYER_ORDER_STAGES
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
    limits = record.get("purchase_limits")
    if limits is not None:
        trace["purchase_limits"] = _select(limits, PURCHASE_LIMIT_FIELDS)
    if record.get("recent_rounds") is not None:
        trace["recent_rounds"] = record["recent_rounds"]
    return trace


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
    trace = {
        **_proposal_origin(record, event_name),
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
    if record.get("recent_rounds") is not None:
        trace["recent_rounds"] = record["recent_rounds"]
    return trace


def _defender_decision_trace(
    decision: dict[str, Any], event_name: str,
) -> dict[str, Any]:
    """Exporte a política e, quando registrado, o recorte citado."""
    trace = _decision_trace(decision, event_name, ("policy",))
    if decision.get("signal_scope") is not None:
        trace["signal_scope"] = decision["signal_scope"]
    if decision.get("observed_values") is not None:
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


def round_decision_chain(
    row: RoundRecord, event_name: str, *,
    previous: RoundRecord | None = None,
    following: RoundRecord | None = None,
) -> dict[str, object]:
    """Ligue as etapas observadas e a próxima decisão registrada."""
    checkout = checkout_summary(row)
    defense = row["defender"]
    applied = row["next_policy"] if row["phase"] == RoundPhase.COMPLETE else None
    following_buyer = None
    if following is not None and following["buyer"] is not None:
        following_buyer = {
            "round": following["number"],
            "policy": following["policy"],
            "decision": _buyer_choice(following["buyer"], event_name),
        }
    return {
        "action": _buyer_choice(row["buyer"], event_name),
        "response": (
            {**checkout, "buyer_orders": own_order_outcomes(row)}
            if checkout is not None else None
        ),
        "observation": {
            "signal": defense["decision"]["signal"],
            "signal_scope": defense["decision"].get("signal_scope"),
            "observed_values": _signal_values(defense),
            "related_order_ids": list(defender_signal_order_ids(defense)),
        } if defense is not None else None,
        "next_decision": {
            "defender": (
                _defender_decision_trace(defense["decision"], event_name)
                if defense is not None else None
            ),
            "defender_source": (
                defense.get("source") if defense is not None else None
            ),
            "policy_for_next_round": applied,
            "following_buyer": following_buyer,
        },
        "changes": compare_rounds(previous, row),
    }


def _buyer_choice(
    record: dict[str, Any] | None, event_name: str,
) -> dict[str, object] | None:
    """Vincule uma proposta de compra ao sinal e à margem que a sustentam."""
    if record is None:
        return None
    decision = record["decision"]
    signal = decision["signal"]
    observation = record["observation"]
    sale = observation["sale"]
    values = {
        "stock": {"available_quantity": sale["available_quantity"]},
        "budget": {
            "remaining_budget_cents": observation["remaining_budget_cents"],
        },
        "quota": {"account_limit": sale["account_limit"]},
        "purchase_limit": {"max_purchase_quantity": record["max_purchase_quantity"]},
        "demand": {"requested_quantity": observation["requested_quantity"]},
        "policy": {"policy": observation.get("current_policy")},
        "policy_change": {
            "previous_policy": (observation.get("previous_round") or {}).get(
                "policy",
            ),
            "policy": observation.get("current_policy"),
        },
    }.get(signal, {})
    order_id = decision.get("related_order_id")
    if order_id is not None:
        values = next(
            (
                {
                    field: order[field]
                    for field in (*OUTCOME_FIELDS, *BUYER_ORDER_STAGES)
                    if field in order
                }
                for order in observation["orders"]
                if order["order_id"] == order_id
            ),
            {},
        )
    return {
        **_decision_trace(
            decision, event_name, ("action", "quantity", "related_order_id"),
        ),
        "max_purchase_quantity": record["max_purchase_quantity"],
        "source": record.get("source"),
        "observed_values": values,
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


def _signal_values(record: dict[str, Any]) -> dict[str, int | str]:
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
