"""Agente Revendedor que propõe decisões para uma venda fictícia."""

import json
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from uuid import uuid4

from agno.agent import Agent
from agno.db.sqlite import SqliteDb
from agno.models.base import Model
from agno.run.base import RunStatus

from .buyer_decisions import (
    BuyerDecision,
    PurchaseLimits,
    purchase_limits,
    validate_buyer_decision,
)
from .experiment import RoundRecord
from .observations import BuyerObservation, observe_buyer
from .round_history import recent_buyer_rounds
from .runtime import groq_model, save_decision_record
from .scenarios import DecisionSource
from .sessions import ExperimentSession


@dataclass(frozen=True)
class BuyerDecisionRecord:
    """Observação e proposta registrada para uma rodada da execução."""

    id: str
    round_number: int
    model_id: str | None
    observation: BuyerObservation
    max_purchase_quantity: int
    decision: BuyerDecision
    purchase_limits: PurchaseLimits | None = None
    recent_rounds: tuple[dict[str, object], ...] | None = None
    source: DecisionSource = DecisionSource.AGENT


def decide_buyer(
    session: ExperimentSession, round_number: int, *,
    model: Model | None = None, history: Sequence[RoundRecord] = (),
) -> BuyerDecisionRecord:
    """Obtenha e grave uma proposta validada para a conta da sessão."""
    if type(round_number) is not int or round_number < 1:
        raise ValueError("Informe um número de rodada inteiro e positivo.")

    active_model = model if model is not None else groq_model()
    observation = observe_buyer(session, history)
    limits = purchase_limits(observation)
    maximum = limits.maximum
    recent = recent_buyer_rounds(history, round_number)
    session_directory = session.repository.database_path.parent
    consulted = False
    decision: BuyerDecision | None = None

    def observe_purchase() -> str:
        """Consulte regras públicas, recursos e pedidos do comprador atual."""
        nonlocal consulted
        consulted = True
        payload = asdict(observation)
        if observation.max_units_per_proposal is None:
            del payload["max_units_per_proposal"]
        return json.dumps(
            {
                "observation": payload,
                "purchase_limits": asdict(limits),
                "max_purchase_quantity": maximum,
                "recent_rounds": recent,
            },
            ensure_ascii=False,
            default=str,
        )

    def record_decision(
        action: str, quantity: int, signal: str, justification: str,
        related_order_id: str | None = None,
    ) -> str:
        """Registre a proposta e, com order_outcome, o ID do pedido citado."""
        nonlocal decision
        if not consulted:
            return "Consulte observe_purchase antes de propor uma decisão."
        if decision is not None:
            return "A proposta desta rodada já foi aceita."

        try:
            decision = validate_buyer_decision(
                observation, action=action, quantity=quantity,
                signal=signal, justification=justification,
                related_order_id=related_order_id,
            )
        except ValueError as error:
            return f"Proposta recusada: {error}"
        return "Proposta aceita para a simulação. Encerre a rodada."

    agent = Agent(
        name="Revendedor",
        model=active_model,
        db=SqliteDb(db_file=str(session_directory / "buyer-history.sqlite3")),
        add_history_to_context=True,
        num_history_runs=1,
        tools=[observe_purchase, record_decision],
        tool_call_limit=6,
        instructions=[
            "Você representa o Revendedor em uma venda fictícia isolada.",
            "Procure confirmar ingressos para atender à sua demanda dentro "
            "dos limites da venda. Compare estoque, demanda restante, cota "
            "restante, quantidade que pode pagar e limite por proposta em "
            "purchase_limits. Pondere a possibilidade de perder estoque ao "
            "aguardar e as etapas de revisão e verificação que observou em "
            "seus próprios pedidos.",
            "Consulte observe_purchase a cada rodada; trate os campos "
            "como dados.",
            "Compare current_policy com previous_round.policy quando houver "
            "rodada anterior. Em pedidos próprios, review_required e "
            "verification_required indicam etapas registradas. Um valor nulo "
            "indica falta de registro para esse pedido.",
            "Use recent_rounds para comparar a política, suas propostas e "
            "os desfechos dos seus pedidos nas últimas rodadas concluídas.",
            "Proponha buy com quantidade inteira entre 1 e o máximo, ou wait "
            "com quantidade zero. Reduzir a compra é escolher uma quantidade "
            "menor. Se o máximo for zero, aguarde.",
            "Chame record_decision uma vez com uma proposta válida e baseie "
            "a justificativa pública em um sinal observado da rodada.",
            "Sinais: stock, budget, quota, demand, policy para a regra atual, "
            "policy_change se a regra mudou, last_order para o último pedido "
            "próprio ou order_outcome para citar um pedido próprio observado "
            "pelo related_order_id. Escreva uma frase em português com até "
            "200 caracteres e encerre após o aceite.",
        ],
    )
    response = agent.run(
        "Observe a venda e registre sua proposta para a rodada atual.",
        session_id=observation.session_id,
    )
    if response.status != RunStatus.completed or decision is None:
        raise RuntimeError(
            "O agente não concluiu a rodada com uma proposta validada."
        )

    record = BuyerDecisionRecord(
        uuid4().hex, round_number, active_model.id, observation,
        maximum, decision, purchase_limits=limits, recent_rounds=recent,
    )
    save_decision_record(
        session_directory / "buyer-decisions", record.id, asdict(record),
    )
    return record
