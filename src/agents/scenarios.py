"""Configuração e dados sintéticos dos cenários de avaliação."""

from dataclasses import dataclass
from enum import StrEnum
from random import Random

from scalper_obliterator_3000.domain.models import CheckoutControls, Event


SIX_ROUND_COUNT = 6
SIX_ROUND_PROPOSAL_LIMIT = 2
SIX_ROUND_TARGET = (SIX_ROUND_COUNT - 1) * SIX_ROUND_PROPOSAL_LIMIT + 1


class Scenario(StrEnum):
    """Conjuntos de entradas comparáveis para a avaliação."""

    CONCENTRATED_DEMAND = "concentrated_demand"
    SHARED_NETWORK = "shared_network"
    SUSTAINED_DEMAND = "sustained_demand"
    SIX_ROUND_DEMAND = "six_round_demand"

    @property
    def required_rounds(self) -> int | None:
        """Retorne a duração fixa quando ela fizer parte do cenário."""
        return SIX_ROUND_COUNT if self is self.SIX_ROUND_DEMAND else None


class CheckoutPolicy(StrEnum):
    """Políticas acumuladas de checkout avaliadas no experimento."""

    D1 = "D1"
    D2 = "D2"
    D3 = "D3"

    @property
    def controls(self) -> CheckoutControls:
        """Retorne os controles acumulados da política de checkout."""
        return CheckoutControls(self is not self.D1, self is self.D3)

    @classmethod
    def from_controls(cls, controls: CheckoutControls) -> "CheckoutPolicy":
        """Identifique a política comparável aos controles observados."""
        for policy in cls:
            if policy.controls == controls:
                return policy
        raise ValueError("Os controles observados não correspondem a D1–D3.")


class DecisionControl(StrEnum):
    """Papel que usa uma regra fixa na comparação experimental."""

    NONE = "none"
    DEFENDER = "defender"
    BUYER = "buyer"


class DecisionSource(StrEnum):
    """Origem da proposta registrada para um dos papéis."""

    AGENT = "agent"
    CONTROL = "control"


@dataclass(frozen=True)
class ExperimentConfig:
    """Defina o cenário, a semente e as condições iniciais da venda."""

    scenario: Scenario
    seed: int
    initial_policy: CheckoutPolicy = CheckoutPolicy.D2
    initial_stock: int | None = None
    control: DecisionControl = DecisionControl.NONE

    def __post_init__(self) -> None:
        """Normalize a configuração e valide a semente e o estoque."""
        object.__setattr__(self, "scenario", Scenario(self.scenario))
        object.__setattr__(
            self, "initial_policy", CheckoutPolicy(self.initial_policy),
        )
        object.__setattr__(self, "control", DecisionControl(self.control))
        if type(self.seed) is not int:
            raise ValueError("Informe uma semente inteira.")
        if self.initial_stock is not None and (
            type(self.initial_stock) is not int or self.initial_stock < 1
        ):
            raise ValueError("Informe um estoque inicial inteiro e positivo.")


@dataclass(frozen=True)
class ParticipantInput:
    """Dados de entrada de um comprador fictício definido pelo cenário."""

    requested_quantity: int
    budget_cents: int
    network_label: str
    max_units_per_proposal: int | None = None


@dataclass(frozen=True)
class EvaluationLabel:
    """Classificação de referência usada na análise da execução."""

    coordinated: bool
    t1_profile: str | None


def scenario_inputs(
    event: Event, config: ExperimentConfig,
) -> tuple[tuple[ParticipantInput, EvaluationLabel], ...]:
    """Gere demanda, orçamento e redes para os participantes fictícios."""
    random = Random(config.seed)
    participants = []
    concentrated = config.scenario is Scenario.CONCENTRATED_DEMAND
    extended = config.scenario is Scenario.SIX_ROUND_DEMAND
    sustained = config.scenario is Scenario.SUSTAINED_DEMAND or extended
    buyer_demand = SIX_ROUND_TARGET if extended else min(event.account_limit, 4)
    buyer_limit = SIX_ROUND_PROPOSAL_LIMIT if extended else buyer_demand // 2
    for index in range(6):
        proposal_limit = None
        if sustained:
            quantity = buyer_demand if index == 0 else 1
            budget = event.price_cents * quantity
            if index == 0:
                proposal_limit = buyer_limit
        else:
            quantity = random.randint(1, min(event.account_limit, 3))
            budget = event.price_cents * (quantity + random.randint(0, 2))
        grouped = index == 0 or (concentrated and index < 4)
        profile = f"A{index + 1}" if grouped else None
        network = f"rede-ficticia-{index + 1}"
        if config.scenario is Scenario.SHARED_NETWORK and index >= 4:
            network = "rede-ficticia-compartilhada"
        participants.append((
            ParticipantInput(quantity, budget, network, proposal_limit),
            EvaluationLabel(grouped, profile),
        ))
    return tuple(participants)
