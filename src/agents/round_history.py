"""Projeções do histórico para os agentes e a avaliação da venda."""

from collections.abc import Sequence

from scalper_obliterator_3000.domain.models import OrderStatus

from .experiment import RoundPhase, RoundRecord

RECENT_ROUND_LIMIT = 2


def _recent_completed(
    history: Sequence[RoundRecord], before: int,
) -> list[RoundRecord]:
    """Selecione as rodadas concluídas antes da decisão atual."""
    return [
        row for row in history
        if row["number"] < before and row["phase"] == RoundPhase.COMPLETE
    ][-RECENT_ROUND_LIMIT:]


def own_order_outcomes(row: RoundRecord) -> list[dict[str, object]]:
    """Selecione as etapas e os desfechos dos pedidos do Revendedor."""
    return [
        {
            "order_id": order_id,
            "quantity": order["quantity"],
            "initial_status": order["initial_status"],
            "status": order["status"],
            "refusal_reason": order["refusal_reason"],
            "review_required": (
                order["initial_status"] == OrderStatus.IN_REVIEW
                or order["review"] is not None
            ),
        }
        for order_id, order in row["purchases"].items()
        if order["role"] == "buyer"
    ]


def checkout_summary(row: RoundRecord) -> dict[str, int] | None:
    """Resuma o resultado registrado depois que o checkout terminar."""
    if row["available_after"] is None:
        return None
    orders = row["purchases"].values()
    return {
        "order_count": len(orders),
        "confirmed_units": sum(
            order["quantity"]
            for order in orders if order["status"] == OrderStatus.CONFIRMED
        ),
        "refused_orders": sum(
            order["status"] == OrderStatus.REFUSED for order in orders
        ),
        "reviewed_orders": sum(order["review"] is not None for order in orders),
        "verification_requests": sum(
            order["initial_status"] == OrderStatus.AWAITING_VERIFICATION
            for order in orders
        ),
        "available_after": row["available_after"],
    }


def recent_buyer_rounds(
    history: Sequence[RoundRecord], before: int,
) -> tuple[dict[str, object], ...]:
    """Resuma apenas regras públicas e resultados da própria conta."""
    return tuple(
        {
            "number": row["number"],
            "policy": row["policy"],
            "action": buyer["decision"]["action"],
            "quantity": buyer["decision"]["quantity"],
            "max_purchase_quantity": buyer["max_purchase_quantity"],
            "orders": own_order_outcomes(row),
        }
        for row in _recent_completed(history, before)
        if (buyer := row["buyer"]) is not None
    )


def recent_defender_rounds(
    history: Sequence[RoundRecord], before: int,
) -> tuple[dict[str, object], ...]:
    """Resuma desfechos do checkout e escolhas feitas pelo próprio Defensor."""
    return tuple(
        {
            "number": row["number"],
            "policy": row["policy"],
            "checkout": checkout_summary(row),
            "next_policy": row["next_policy"],
            "signal": defender["decision"]["signal"],
            "signal_scope": defender["decision"].get("signal_scope"),
        }
        for row in _recent_completed(history, before)
        if (defender := row["defender"]) is not None
    )


def _checkout_outcomes(row: RoundRecord) -> list[tuple[object, ...]]:
    """Compare resultados próprios sem confundir IDs com mudança de desfecho."""
    return [
        (
            order["initial_status"], order["status"],
            order["refusal_reason"], order["review_required"],
        )
        for order in own_order_outcomes(row)
    ]


def compare_rounds(
    previous: RoundRecord | None, current: RoundRecord,
) -> dict[str, object] | None:
    """Calcule mudanças entre rodadas consecutivas com dados salvos."""
    if previous is None or previous["number"] + 1 != current["number"]:
        return None

    changes: dict[str, object] = {
        "previous_round": previous["number"],
        "previous_policy": previous["policy"],
        "current_policy": current["policy"],
        "policy_changed": previous["policy"] != current["policy"],
    }
    before, after = previous["buyer"], current["buyer"]
    if before is not None and after is not None:
        before_action, after_action = before["decision"], after["decision"]
        changes["buyer_action_changed"] = (
            before_action["action"] != after_action["action"]
        )
        changes["buyer_quantity_delta"] = (
            after_action["quantity"] - before_action["quantity"]
        )
    previous_checkout, current_checkout = (
        checkout_summary(previous), checkout_summary(current),
    )
    if previous_checkout is not None and current_checkout is not None:
        changes["buyer_outcome_changed"] = (
            _checkout_outcomes(previous) != _checkout_outcomes(current)
        )
        changes["confirmed_units_delta"] = (
            current_checkout["confirmed_units"]
            - previous_checkout["confirmed_units"]
        )
        changes["refused_orders_delta"] = (
            current_checkout["refused_orders"]
            - previous_checkout["refused_orders"]
        )
    return changes
