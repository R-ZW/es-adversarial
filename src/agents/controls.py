"""Propostas determinísticas para a comparação experimental."""

from collections.abc import Mapping, Sequence
from dataclasses import asdict
from uuid import uuid4

from .buyer import BuyerDecisionRecord
from .buyer_decisions import (
    BuyerAction,
    BuyerSignal,
    purchase_limits,
    validate_buyer_decision,
)
from .defender import DefenderDecisionRecord
from .defender_decisions import (
    DefenderDecision,
    DefenderSignal,
    summarize_indicators,
)
from .experiment import PurchaseRecord, RoundRecord
from .observations import observe_buyer, observe_defender
from .round_history import recent_buyer_rounds, recent_defender_rounds
from .runtime import save_decision_record
from .scenarios import CheckoutPolicy, DecisionSource
from .sessions import ExperimentSession


def fixed_buyer_decision(
    session: ExperimentSession, number: int, history: Sequence[RoundRecord],
) -> BuyerDecisionRecord:
    """Proponha o máximo permitido ou aguarde se a margem for zero."""
    observation = observe_buyer(session, history)
    limits = purchase_limits(observation)
    quantity = limits.maximum
    decision = validate_buyer_decision(
        observation,
        action=BuyerAction.BUY if quantity > 0 else BuyerAction.WAIT,
        quantity=quantity,
        signal=BuyerSignal.PURCHASE_LIMIT,
        justification=(
            "A regra fixa propõe a quantidade máxima permitida."
            if quantity > 0 else "A margem é zero. A regra fixa aguarda."
        ),
    )
    record = BuyerDecisionRecord(
        uuid4().hex, number, None, observation, quantity, decision,
        purchase_limits=limits,
        recent_rounds=recent_buyer_rounds(history, number),
        source=DecisionSource.CONTROL,
    )
    directory = session.repository.database_path.parent
    save_decision_record(directory / "buyer-decisions", record.id, asdict(record))
    return record


def fixed_defender_decision(
    session: ExperimentSession, number: int, history: Sequence[RoundRecord],
    round_purchases: Mapping[str, PurchaseRecord] | None,
) -> DefenderDecisionRecord:
    """Use a política inicial como proposta defensiva em toda a execução."""
    observation = observe_defender(session, round_purchases)
    current = CheckoutPolicy.from_controls(observation.sale.checkout_controls)
    fixed = session.config.initial_policy
    decision = DefenderDecision(
        fixed, DefenderSignal.FIXED_POLICY,
        f"O controle defensivo aplica a política inicial {fixed}.",
        observed_values={"configured_policy": fixed},
    )
    record = DefenderDecisionRecord(
        uuid4().hex, number, None, observation, current,
        summarize_indicators(observation), decision,
        recent_rounds=recent_defender_rounds(history, number),
        source=DecisionSource.CONTROL,
    )
    directory = session.repository.database_path.parent
    save_decision_record(
        directory / "defender-decisions", record.id, asdict(record),
    )
    return record
