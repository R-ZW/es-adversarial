"""Rodadas conectadas com agentes roteirizados no lugar do modelo Groq."""

import os
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from agents.buyer import BuyerDecisionRecord
from agents.buyer_decisions import purchase_limits, validate_buyer_decision
from agents.defender import DefenderDecisionRecord
from agents.defender_decisions import (
    summarize_indicators,
    validate_defender_decision,
)
from agents.evaluation import build_evidence
from agents.experiment import (
    PurchaseRecord,
    RoundPhase,
    RoundRecord,
    load_experiment,
    read_history,
    start_experiment,
)
from agents.observations import observe_buyer, observe_defender
from agents.rounds import advance_round
from agents.scenarios import CheckoutPolicy, ExperimentConfig, Scenario
from agents.sessions import ExperimentSession
from scalper_obliterator_3000.domain.models import Event, OrderStatus

MODEL_ID = "agente-roteirizado"
STRICTER_POLICY = {
    CheckoutPolicy.D1: CheckoutPolicy.D2,
    CheckoutPolicy.D2: CheckoutPolicy.D3,
    CheckoutPolicy.D3: CheckoutPolicy.D3,
}


def scripted_buyer(
    session: ExperimentSession, round_number: int, *,
    history: Sequence[RoundRecord] = (), **_: object,
) -> BuyerDecisionRecord:
    """Compre toda a margem observada e aguarde quando ela chega a zero."""
    observation = observe_buyer(session, history)
    limits = purchase_limits(observation)
    maximum = limits.maximum
    if maximum:
        decision = validate_buyer_decision(
            observation, action="buy", quantity=maximum, signal="demand",
            justification="Compra a margem disponível.",
        )
    else:
        decision = validate_buyer_decision(
            observation, action="wait", quantity=0, signal="demand",
            justification="Aguarda porque a margem chegou a zero.",
        )
    return BuyerDecisionRecord(
        uuid4().hex, round_number, MODEL_ID, observation, maximum, decision,
        purchase_limits=limits,
    )


def scripted_defender(
    session: ExperimentSession, round_number: int, *,
    round_purchases: Mapping[str, PurchaseRecord] | None = None,
    **_: object,
) -> DefenderDecisionRecord:
    """Endureça a política em um nível a cada rodada com compras confirmadas."""
    observation = observe_defender(session, round_purchases)
    policy = CheckoutPolicy.from_controls(observation.sale.checkout_controls)
    indicators = summarize_indicators(observation)
    decision = validate_defender_decision(
        observation=observation, policy=STRICTER_POLICY[policy],
        signal="concentration", indicators=indicators,
        justification="Há ingressos confirmados para conter.",
    )
    return DefenderDecisionRecord(
        uuid4().hex, round_number, MODEL_ID, observation, policy, indicators,
        decision,
    )


def unavailable_model(*_: object, **__: object) -> None:
    """Simule o provedor do modelo fora do ar."""
    raise ConnectionError("Provedor indisponível.")


class RoundsTestCase(TestCase):
    """Base com uma execução nova e os agentes roteirizados."""

    def setUp(self) -> None:
        """Crie uma execução de três rodadas que começa em D1."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.event = Event(
            uuid4().hex, "Festival de Rua",
            datetime(2026, 12, 6, 22, 0, tzinfo=UTC), 2500, 16, 4,
        )
        config = ExperimentConfig(
            Scenario.CONCENTRATED_DEMAND, 42, CheckoutPolicy.D1,
        )
        self.run = start_experiment(self.event, config, self.root, rounds=3)

    @contextmanager
    def scripted_agents(self) -> Iterator[None]:
        """Troque as chamadas ao modelo pelos agentes roteirizados."""
        with (
            patch("agents.rounds.decide_buyer", scripted_buyer),
            patch("agents.rounds.decide_defender", scripted_defender),
        ):
            yield

    def play_all_rounds(self) -> list[RoundRecord]:
        """Avance as três rodadas e confirme o fim da execução."""
        with self.scripted_agents():
            records = [advance_round(self.run) for _ in range(3)]
            self.assertIsNone(advance_round(self.run))
        return records


class ConnectedRoundsTest(RoundsTestCase):
    """Ciclo ação, resposta, observação e adaptação entre rodadas."""

    def test_defender_policy_rules_the_next_round(self) -> None:
        """Aplique na rodada seguinte a política escolhida pelo Defensor."""
        records = self.play_all_rounds()
        self.assertEqual(
            [record["policy"] for record in records], ["D1", "D2", "D3"],
        )
        for previous, current in zip(records, records[1:]):
            self.assertEqual(current["policy"], previous["next_policy"])
            self.assertEqual(
                current["available_before"], previous["available_after"],
            )
        self.assertTrue(all(
            record["phase"] == RoundPhase.COMPLETE for record in records
        ))

    def test_checkout_follows_the_policy_of_each_round(self) -> None:
        """Confirme direto em D1 e passe pela verificação em D3."""
        first, _, third = self.play_all_rounds()
        self.assertTrue(all(
            purchase["initial_status"] == OrderStatus.CONFIRMED
            for purchase in first["purchases"].values()
        ))
        self.assertTrue(third["purchases"])
        for purchase in third["purchases"].values():
            self.assertEqual(
                purchase["initial_status"], OrderStatus.AWAITING_VERIFICATION,
            )
            self.assertEqual(purchase["status"], OrderStatus.CONFIRMED)

    def test_buyer_waits_after_its_demand_is_met(self) -> None:
        """Mude a decisão do Revendedor quando a observação zera a margem."""
        first, second, _ = self.play_all_rounds()
        bought = first["buyer"]["decision"]
        self.assertEqual(bought["action"], "buy")
        self.assertEqual(
            bought["quantity"], first["buyer"]["max_purchase_quantity"],
        )
        self.assertIn("buyer", [
            purchase["role"] for purchase in first["purchases"].values()
        ])
        self.assertEqual(second["buyer"]["decision"]["action"], "wait")
        self.assertEqual(second["buyer"]["max_purchase_quantity"], 0)

    def test_history_is_saved_and_reopened(self) -> None:
        """Reabra a execução e leia as três rodadas gravadas."""
        self.play_all_rounds()
        reopened = load_experiment(self.root, self.run.session.id)
        self.assertEqual(reopened.round_limit, 3)
        history = read_history(reopened)
        self.assertEqual([record["number"] for record in history], [1, 2, 3])
        self.assertTrue(all(
            record["phase"] == RoundPhase.COMPLETE for record in history
        ))

    def test_export_links_decisions_between_rounds(self) -> None:
        """Ligue as trocas de política e de ação às rodadas que as aplicaram."""
        self.play_all_rounds()
        evidence = build_evidence(self.run)
        self.assertEqual(evidence["completed_rounds"], [1, 2, 3])
        self.assertEqual(
            [
                (change["observed_round"], change["applied_round"])
                for change in evidence["policy_changes"]
            ],
            [(1, 2), (2, 3)],
        )
        self.assertEqual(
            [
                (change["previous_round"], change["decision_round"])
                for change in evidence["buyer_changes"]
            ],
            [(1, 2)],
        )


class RoundRecoveryTest(RoundsTestCase):
    """Retomada da rodada depois de uma falha na decisão de um agente."""

    def test_failed_defender_resumes_without_repeating_checkout(self) -> None:
        """Retome a rodada salva sem enviar de novo os pedidos ao checkout."""
        with (
            patch("agents.rounds.decide_buyer", scripted_buyer),
            patch("agents.rounds.decide_defender", unavailable_model),
            self.assertRaisesRegex(RuntimeError, "Defensor indisponível"),
        ):
            advance_round(self.run)
        [saved] = read_history(self.run)
        self.assertEqual(saved["phase"], RoundPhase.DEFENDER)
        purchases = len(saved["purchases"])
        with self.scripted_agents():
            record = advance_round(self.run)
        self.assertEqual(record["number"], 1)
        self.assertEqual(record["phase"], RoundPhase.COMPLETE)
        self.assertEqual(len(record["purchases"]), purchases)
        self.assertEqual(len(observe_defender(self.run.session).orders), purchases)

    def test_missing_groq_key_stops_before_the_buyer_decision(self) -> None:
        """Explique a falta da chave e guarde a rodada para retomar."""
        environment = {
            name: value for name, value in os.environ.items()
            if name != "GROQ_API_KEY"
        }
        with (
            patch.dict(os.environ, environment, clear=True),
            patch("agents.runtime.load_dotenv"),
            self.assertRaisesRegex(RuntimeError, "Revendedor") as raised,
        ):
            advance_round(self.run)
        self.assertIn(self.run.session.id, str(raised.exception))
        self.assertIn("GROQ_API_KEY", str(raised.exception.__cause__))
        [saved] = read_history(self.run)
        self.assertEqual(saved["phase"], RoundPhase.BUYER)
        self.assertEqual(saved["purchases"], {})

    def test_rejects_round_that_was_already_replaced(self) -> None:
        """Recuse o avanço pedido a partir de uma rodada desatualizada."""
        with self.assertRaisesRegex(ValueError, "já foi substituída"):
            advance_round(self.run, expected_number=2)


class StartExperimentTest(TestCase):
    """Duração das execuções criadas pela CLI e pelo painel."""

    def setUp(self) -> None:
        """Prepare o diretório das execuções e um evento de 16 lugares."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.event = Event(
            uuid4().hex, "Festival de Rua",
            datetime(2026, 12, 6, 22, 0, tzinfo=UTC), 2500, 16, 4,
        )

    def test_rejects_non_positive_round_limit(self) -> None:
        """Recuse execuções sem rodadas."""
        config = ExperimentConfig(Scenario.SHARED_NETWORK, 42)
        with self.assertRaisesRegex(ValueError, "limite positivo"):
            start_experiment(self.event, config, self.root, rounds=0)

    def test_six_round_scenario_uses_exactly_six_rounds(self) -> None:
        """Use seis rodadas por padrão e recuse outra duração."""
        config = ExperimentConfig(Scenario.SIX_ROUND_DEMAND, 42)
        with self.assertRaisesRegex(ValueError, "exatamente 6 rodadas"):
            start_experiment(self.event, config, self.root, rounds=4)
        run = start_experiment(self.event, config, self.root)
        self.assertEqual(run.round_limit, 6)
