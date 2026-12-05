"""Coordenação das decisões e do checkout fictício de cada rodada."""

from collections.abc import Sequence
from dataclasses import asdict, replace
from datetime import datetime, timedelta
from random import Random
from typing import Any, Literal
from uuid import NAMESPACE_URL, uuid5

from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.domain.models import (
    Order,
    OrderRequest,
    OrderStatus,
    ReviewDecision,
)
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)

from .buyer import decide_buyer
from .buyer_decisions import BuyerAction
from .controls import fixed_buyer_decision, fixed_defender_decision
from .defender import apply_defender_policy, decide_defender
from .experiment import (
    ExperimentRun,
    PurchaseRecord,
    RoundPhase,
    RoundRecord,
    find_proposal,
    lock_experiment,
    read_history,
    save_round,
)
from .observations import observe_defender
from .scenarios import CheckoutPolicy, DecisionControl
from .sessions import ExperimentSession, SessionParticipant

ROUND_INTERVAL = timedelta(seconds=30)


def next_round_number(history: list[RoundRecord]) -> int:
    """Identifique a rodada pendente ou a próxima ainda por iniciar."""
    if not history:
        return 1
    last = history[-1]
    return last["number"] + (last["phase"] == RoundPhase.COMPLETE)


def advance_round(
    run: ExperimentRun, *, expected_number: int | None = None,
) -> RoundRecord | None:
    """Conclua a próxima rodada ou retome a etapa salva da rodada atual."""
    with lock_experiment(run):
        history = read_history(run)
        number = next_round_number(history)
        if expected_number is not None and expected_number != number:
            raise ValueError("A rodada exibida já foi substituída.")
        if number > run.round_limit:
            return None
        last = history[-1] if history else None
        if last is not None and last["phase"] != RoundPhase.COMPLETE:
            record = last
            session = _session_at(run.session, record["simulated_at"])
        else:
            simulated_at = run.started_at + ROUND_INTERVAL * (number - 1)
            session = _session_at(run.session, simulated_at.isoformat())
            record = _begin_round(session, number, simulated_at)
            save_round(run, record)

        if record["phase"] == RoundPhase.BUYER:
            record["buyer"] = _proposal(
                run, session, "buyer", record["number"], history=history,
            )
            record["phase"] = RoundPhase.CHECKOUT
            save_round(run, record)

        if record["phase"] == RoundPhase.CHECKOUT:
            _process_purchases(run, session, record)
            record["available_after"] = observe_defender(
                session,
            ).sale.available_quantity
            record["phase"] = RoundPhase.DEFENDER
            save_round(run, record)

        if record["phase"] == RoundPhase.DEFENDER:
            proposal = _proposal(
                run, session, "defender", record["number"],
                history=history,
                round_purchases=record["purchases"],
            )
            record["defender"] = proposal
            record["next_policy"] = CheckoutPolicy(
                proposal["decision"]["policy"],
            )
            record["phase"] = RoundPhase.APPLY_POLICY
            save_round(run, record)

        defense = record["defender"]
        next_policy = record["next_policy"]
        if defense is None or next_policy is None:
            raise ValueError("A rodada ficou sem uma política registrada.")
        apply_defender_policy(
            session, defense["observation"]["session_id"],
            CheckoutPolicy(next_policy),
            expected=CheckoutPolicy(record["policy"]),
        )
        record["phase"] = RoundPhase.COMPLETE
        save_round(run, record)
        return record


def _session_at(
    session: ExperimentSession, simulated_at: str,
) -> ExperimentSession:
    """Use o mesmo instante lógico no checkout e nas duas observações."""
    instant = datetime.fromisoformat(simulated_at)

    def clock() -> datetime:
        """Mantenha o instante da rodada fixo durante a execução."""
        return instant

    repository = SQLiteTicketingRepository(
        session.repository.database_path, clock=clock,
    )
    return replace(session, repository=repository)


def _begin_round(
    session: ExperimentSession, number: int, simulated_at: datetime,
) -> RoundRecord:
    """Registre as condições da venda antes das novas solicitações."""
    sale = observe_defender(session).sale
    return RoundRecord(
        number=number, simulated_at=simulated_at.isoformat(),
        phase=RoundPhase.BUYER,
        policy=CheckoutPolicy.from_controls(sale.checkout_controls),
        available_before=sale.available_quantity, buyer=None, purchases={},
        defender=None, available_after=None, next_policy=None,
    )


def _proposal(
    run: ExperimentRun, session: ExperimentSession,
    role: Literal["buyer", "defender"], number: int,
    *, history: Sequence[RoundRecord] = (),
    round_purchases: dict[str, PurchaseRecord] | None = None,
) -> dict[str, Any]:
    """Recupere ou solicite uma decisão para a fase atual."""
    saved = find_proposal(run, role, number)
    if saved is not None:
        return saved
    control = session.config.control
    if role == "buyer" and control is DecisionControl.BUYER:
        return asdict(fixed_buyer_decision(session, number, history))
    if role == "defender" and control is DecisionControl.DEFENDER:
        return asdict(fixed_defender_decision(
            session, number, history, round_purchases,
        ))
    try:
        if role == "buyer":
            return asdict(decide_buyer(session, number, history=history))
        return asdict(decide_defender(
            session, number, round_purchases=round_purchases, history=history,
        ))
    except Exception as error:
        label = "Revendedor" if role == "buyer" else "Defensor"
        raise RuntimeError(
            f"Rodada {number}: decisão do {label} indisponível. "
            f"Confira a configuração Groq e retome a execução {session.id}."
        ) from error


def _arrivals(
    session: ExperimentSession, number: int, round_limit: int,
) -> list[SessionParticipant]:
    """Distribua as chegadas fixas pela semente e mantenha o par junto."""
    background = list(session.participants[1:-2])
    Random(session.config.seed).shuffle(background)
    groups = [session.participants[-2:], *((item,) for item in background)]
    return [
        participant
        for index, group in enumerate(groups)
        if index % round_limit == number - 1
        for participant in group
    ]


def _process_purchases(
    run: ExperimentRun, session: ExperimentSession, record: RoundRecord,
) -> None:
    """Processe as chegadas e a proposta do comprador pelo checkout."""
    buyer = record["buyer"]
    if buyer is None or buyer["observation"]["session_id"] != (
        f"{session.id}:buyer"
    ):
        raise ValueError("A proposta de compra pertence a outra execução.")
    proposal = buyer["decision"]
    action = BuyerAction(proposal["action"])
    quantity = proposal["quantity"]
    if action is BuyerAction.BUY and (
        type(quantity) is not int or not 1 <= quantity <= (
            buyer["max_purchase_quantity"]
        )
    ):
        raise ValueError("A quantidade registrada excede a proposta válida.")
    checkout = CheckoutService(session.repository, session.repository.clock)
    for participant in _arrivals(session, record["number"], run.round_limit):
        _process_order(
            run, record, checkout, participant, "background",
            participant.scenario_input.requested_quantity,
        )
    if action is BuyerAction.BUY:
        _process_order(
            run, record, checkout, session.buyer, "buyer", quantity,
        )


def _process_order(
    run: ExperimentRun, record: RoundRecord, checkout: CheckoutService,
    participant: SessionParticipant, role: str, quantity: int,
) -> None:
    """Retome o mesmo pedido até registrar seu desfecho no histórico."""
    identity = f"{run.session.id}/{record['number']}/{participant.account_id}"
    order_id = uuid5(NAMESPACE_URL, f"scalper-obliterator-3000/{identity}").hex
    saved = record["purchases"].get(order_id)
    if saved is not None and saved["status"] is not None:
        return

    order = checkout.place_order(OrderRequest(
        order_id, participant.account_id, run.session.sale_id, quantity,
        participant.scenario_input.network_label,
    ))
    if saved is None:
        saved = PurchaseRecord(
            participant_id=participant.account_id, role=role,
            quantity=quantity,
            initial_status=order.status, status=None, refusal_reason=None,
            review=None,
        )
        record["purchases"][order_id] = saved
        save_round(run, record)

    order = _settle_order(checkout, order)
    saved["status"] = order.status
    saved["refusal_reason"] = order.refusal_reason
    saved["review"] = _review(checkout, order_id)
    save_round(run, record)


def _settle_order(checkout: CheckoutService, order: Order) -> Order:
    """Conclua verificação e revisão sintéticas no relógio da rodada."""
    request = order.request
    if order.status is OrderStatus.AWAITING_VERIFICATION:
        order = checkout.complete_verification(
            request.account_id, request.id, f"titular-{request.account_id}",
        )
    if order.status is OrderStatus.IN_REVIEW:
        checkout.submit_appeal(
            request.account_id, request.id, "Compra da simulação local.",
        )
        order = checkout.decide_review(
            request.id, ReviewDecision.APPROVE,
            "Revisão sintética com revalidação de saldo e cota.",
        )
    return order


def _review(
    checkout: CheckoutService, order_id: str,
) -> dict[str, object] | None:
    """Recupere o vínculo e o desfecho administrativo se houve revisão."""
    if not any(
        item.request.id == order_id for item in checkout.list_review_orders()
    ):
        return None
    details = checkout.get_review_details(order_id)
    return {
        "matching_order_id": details.matching_order.request.id,
        "appealed": details.appealed_at is not None,
        "decision": details.decision,
    }
