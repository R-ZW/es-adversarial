"""Persistência do progresso e do histórico de uma execução isolada."""

import json
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Any, Literal, TypedDict

from scalper_obliterator_3000.domain.models import Event, OrderStatus
from scalper_obliterator_3000.domain.policies import utc_now

from .runtime import save_decision_record
from .scenarios import CheckoutPolicy, ExperimentConfig
from .sessions import ExperimentSession, create_session, load_session


class RoundPhase(StrEnum):
    """Etapa a partir da qual a rodada pode ser retomada."""

    BUYER = "buyer"
    CHECKOUT = "checkout"
    DEFENDER = "defender"
    APPLY_POLICY = "apply_policy"
    COMPLETE = "complete"


class PurchaseRecord(TypedDict):
    """Desfechos observáveis de uma solicitação processada na rodada."""

    participant_id: str
    role: str
    quantity: int
    initial_status: OrderStatus
    status: OrderStatus | None
    refusal_reason: str | None
    review: dict[str, object] | None


class RoundRecord(TypedDict):
    """Estado persistido da rodada e evidência para o avaliador."""

    number: int
    simulated_at: str
    phase: RoundPhase
    policy: CheckoutPolicy
    available_before: int
    buyer: dict[str, Any] | None
    purchases: dict[str, PurchaseRecord]
    defender: dict[str, Any] | None
    available_after: int | None
    next_policy: CheckoutPolicy | None


@dataclass(frozen=True)
class ExperimentRun:
    """Sessão de venda com duração e relógio inicial persistidos."""

    session: ExperimentSession
    round_limit: int
    started_at: datetime

    @property
    def directory(self) -> Path:
        """Retorne o diretório isolado dos resultados da execução."""
        return self.session.repository.database_path.parent


def start_experiment(
    event: Event, config: ExperimentConfig, directory: Path, *,
    rounds: int | None = None,
) -> ExperimentRun:
    """Prepare a venda e grave a duração e o início do relógio lógico."""
    required_rounds = config.scenario.required_rounds
    if rounds is None:
        rounds = required_rounds or 4
    if type(rounds) is not int or rounds < 1:
        raise ValueError("Informe um limite positivo de rodadas.")
    if required_rounds is not None and rounds != required_rounds:
        raise ValueError(
            f"Este cenário usa exatamente {required_rounds} rodadas.",
        )
    session = create_session(event, config, directory)
    run = ExperimentRun(session, rounds, utc_now().replace(microsecond=0))
    save_decision_record(run.directory, "experiment", {
        "round_limit": rounds, "started_at": run.started_at.isoformat(),
    })
    return run


def load_experiment(directory: Path, experiment_id: str) -> ExperimentRun:
    """Reabra a duração, a venda e o relógio da execução existente."""
    session = load_session(directory, experiment_id)
    settings_path = session.repository.database_path.parent / "experiment.json"
    if not settings_path.is_file():
        raise ValueError("A execução ainda não tem rodadas configuradas.")
    settings = json.loads(settings_path.read_text(encoding="utf-8"))
    return ExperimentRun(
        session, settings["round_limit"],
        datetime.fromisoformat(settings["started_at"]),
    )


def read_history(run: ExperimentRun) -> list[RoundRecord]:
    """Leia os registros publicados, inclusive uma rodada em andamento."""
    return [
        json.loads(file.read_text(encoding="utf-8"))
        for file in sorted((run.directory / "rounds").glob("*.json"))
    ]


def save_round(run: ExperimentRun, record: RoundRecord) -> None:
    """Publique o ponto de retomada e os resultados já produzidos."""
    save_decision_record(
        run.directory / "rounds", f"{record['number']:012d}", dict(record),
    )


@contextmanager
def lock_experiment(run: ExperimentRun) -> Iterator[None]:
    """Serialize avanços com um bloqueio liberado no encerramento."""
    path = run.directory / "execution-lock.sqlite3"
    with closing(sqlite3.connect(path, timeout=0)) as connection:
        try:
            connection.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode != sqlite3.SQLITE_BUSY:
                raise
            raise ValueError("Esta execução já está em andamento.") from error
        yield


def find_proposal(
    run: ExperimentRun, role: Literal["buyer", "defender"], number: int,
) -> dict[str, Any] | None:
    """Recupere uma proposta publicada antes da última gravação da rodada."""
    proposals = []
    for file in (run.directory / f"{role}-decisions").glob("*.json"):
        proposal = json.loads(file.read_text(encoding="utf-8"))
        if proposal["round_number"] == number:
            proposals.append(proposal)
    if len(proposals) > 1:
        raise ValueError(
            f"Há mais de uma proposta de {role} na rodada {number}."
        )
    return proposals[0] if proposals else None
