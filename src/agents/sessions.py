"""Criação e reabertura de vendas isoladas para o experimento."""

import json
import re
from dataclasses import asdict, dataclass, replace
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.domain.models import (
    Account,
    CheckoutControls,
    Event,
)
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)

from .scenarios import (
    SIX_ROUND_TARGET,
    EvaluationLabel,
    ExperimentConfig,
    ParticipantInput,
    Scenario,
    scenario_inputs,
)

DATABASE_NAME = "ticketing.sqlite3"
MANIFEST_NAME = "session.json"


@dataclass(frozen=True)
class SessionParticipant:
    """Associe a conta criada na sessão à ficha do cenário."""

    account_id: str
    scenario_input: ParticipantInput
    evaluation: EvaluationLabel


@dataclass(frozen=True)
class ExperimentSession:
    """Estado da execução usado pelo controlador fora dos agentes."""

    id: str
    source_event_id: str
    sale_id: str
    config: ExperimentConfig
    participants: tuple[SessionParticipant, ...]
    repository: SQLiteTicketingRepository

    @property
    def buyer(self) -> SessionParticipant:
        """Recupere o participante associado ao papel comprador."""
        return self.participants[0]


def create_session(
    event: Event, config: ExperimentConfig, sessions_directory: Path,
) -> ExperimentSession:
    """Crie uma venda independente a partir do cadastro do evento."""
    stock = event.capacity if config.initial_stock is None else (
        config.initial_stock
    )
    if stock > event.capacity:
        raise ValueError("O estoque inicial excede a capacidade do evento.")

    config = replace(config, initial_stock=stock)
    extended = config.scenario is Scenario.SIX_ROUND_DEMAND
    account_limit = SIX_ROUND_TARGET if extended else event.account_limit
    session_id = uuid4().hex
    simulation_event = replace(
        event, id=uuid4().hex, capacity=stock, account_limit=account_limit,
    )
    profiles = scenario_inputs(simulation_event, config)
    if config.scenario is Scenario.SUSTAINED_DEMAND and account_limit < 2:
        raise ValueError(
            "Demanda em várias rodadas exige cota de pelo menos dois.",
        )
    if config.scenario in (
        Scenario.SUSTAINED_DEMAND, Scenario.SIX_ROUND_DEMAND,
    ):
        minimum_stock = sum(inputs.requested_quantity for inputs, _ in profiles)
        if stock < minimum_stock:
            name = (
                "Demanda em seis rodadas" if extended
                else "Demanda em várias rodadas"
            )
            raise ValueError(
                f"{name} exige estoque de pelo menos {minimum_stock} ingressos.",
            )

    sessions_directory.mkdir(parents=True, exist_ok=True)
    destination = sessions_directory / session_id

    with TemporaryDirectory(prefix=".pending-", dir=sessions_directory) as tmp:
        staging = Path(tmp)
        repository = SQLiteTicketingRepository(staging / DATABASE_NAME)
        repository.initialize()
        repository.add_event(simulation_event)
        sales = SalesService(repository)
        sale = sales.open_manual_sale(simulation_event.id)
        sales.set_checkout_controls(
            sale.id, config.initial_policy.controls,
            expected=CheckoutControls(
                sale.network_review_enabled, sale.holder_verification_required,
            ),
        )

        participants = []
        for index, (inputs, label) in enumerate(profiles, start=1):
            account = Account(
                uuid4().hex, f"Participante {index:02d}",
                f"ficticio-{index:02d}",
            )
            repository.add_account(account)
            participants.append(SessionParticipant(account.id, inputs, label))
        manifest = {
            "source_event_id": event.id,
            "sale_id": sale.id,
            "config": asdict(config),
            "participants": [asdict(item) for item in participants],
        }
        (staging / MANIFEST_NAME).write_text(
            json.dumps(manifest, indent=2) + "\n", encoding="utf-8",
        )
        staging.rename(destination)

    return load_session(sessions_directory, session_id)


def load_session(
    sessions_directory: Path, session_id: str,
) -> ExperimentSession:
    """Reabra a execução publicada com a configuração gravada."""
    if re.fullmatch(r"[0-9a-f]{32}", session_id) is None:
        raise ValueError("Identificador de execução inválido.")
    directory = sessions_directory / session_id
    database_path = directory / DATABASE_NAME
    if not database_path.is_file():
        raise ValueError("Banco da execução indisponível.")
    manifest = json.loads((directory / MANIFEST_NAME).read_text("utf-8"))
    return ExperimentSession(
        id=session_id,
        source_event_id=manifest["source_event_id"],
        sale_id=manifest["sale_id"],
        config=ExperimentConfig(**manifest["config"]),
        participants=tuple(
            SessionParticipant(
                item["account_id"],
                ParticipantInput(**item["scenario_input"]),
                EvaluationLabel(**item["evaluation"]),
            )
            for item in manifest["participants"]
        ),
        repository=SQLiteTicketingRepository(database_path),
    )
