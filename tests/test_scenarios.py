"""Testes das políticas comparadas e das entradas sintéticas dos cenários."""

from datetime import UTC, datetime
from unittest import TestCase

from agents.scenarios import (
    SIX_ROUND_PROPOSAL_LIMIT,
    SIX_ROUND_TARGET,
    CheckoutPolicy,
    EvaluationLabel,
    ExperimentConfig,
    ParticipantInput,
    Scenario,
    scenario_inputs,
)
from scalper_obliterator_3000.domain.models import CheckoutControls, Event

EVENT = Event(
    "evento-1", "Festival de Rua", datetime(2026, 12, 6, 22, 0, tzinfo=UTC),
    2500, 16, 4,
)


def inputs_for(
    scenario: Scenario, seed: int = 42,
) -> tuple[tuple[ParticipantInput, EvaluationLabel], ...]:
    """Gere as entradas do cenário para o evento padrão dos testes."""
    return scenario_inputs(EVENT, ExperimentConfig(scenario, seed))


class CheckoutPolicyTest(TestCase):
    """Controles acumulados de D1, D2 e D3."""

    def test_policies_accumulate_controls(self) -> None:
        """Some revisão por rede em D2 e verificação de titular em D3."""
        expected = {
            CheckoutPolicy.D1: CheckoutControls(False, False),
            CheckoutPolicy.D2: CheckoutControls(True, False),
            CheckoutPolicy.D3: CheckoutControls(True, True),
        }
        for policy, controls in expected.items():
            with self.subTest(policy=policy):
                self.assertEqual(policy.controls, controls)

    def test_identifies_policy_from_controls(self) -> None:
        """Recupere cada política a partir dos próprios controles."""
        for policy in CheckoutPolicy:
            with self.subTest(policy=policy):
                self.assertIs(
                    CheckoutPolicy.from_controls(policy.controls), policy,
                )

    def test_rejects_controls_outside_d1_to_d3(self) -> None:
        """Recuse verificação de titular sem revisão por rede."""
        with self.assertRaisesRegex(ValueError, "D1–D3"):
            CheckoutPolicy.from_controls(CheckoutControls(False, True))


class ExperimentConfigTest(TestCase):
    """Configuração recebida pela CLI e pelo painel."""

    def test_normalizes_text_values(self) -> None:
        """Converta os textos da CLI para cenário e política."""
        config = ExperimentConfig("shared_network", 42, "D3")
        self.assertIs(config.scenario, Scenario.SHARED_NETWORK)
        self.assertIs(config.initial_policy, CheckoutPolicy.D3)

    def test_rejects_invalid_values(self) -> None:
        """Recuse cenário desconhecido, semente e estoque inválidos."""
        invalid = (
            {"scenario": "outro", "seed": 1},
            {"scenario": "shared_network", "seed": "42"},
            {"scenario": "shared_network", "seed": True},
            {"scenario": "shared_network", "seed": 1, "initial_stock": 0},
        )
        for values in invalid:
            with self.subTest(values=values), self.assertRaises(ValueError):
                ExperimentConfig(**values)

    def test_six_round_scenario_has_fixed_duration(self) -> None:
        """Fixe seis rodadas só no cenário que depende dessa duração."""
        self.assertEqual(Scenario.SIX_ROUND_DEMAND.required_rounds, 6)
        self.assertIsNone(Scenario.SHARED_NETWORK.required_rounds)


class ScenarioInputsTest(TestCase):
    """Compradores fictícios gerados para cada cenário."""

    def test_same_seed_reproduces_inputs(self) -> None:
        """Repita quantidades, orçamentos e redes com a mesma semente."""
        for scenario in Scenario:
            with self.subTest(scenario=scenario):
                self.assertEqual(inputs_for(scenario), inputs_for(scenario))

    def test_quantities_fit_quota_and_budget(self) -> None:
        """Peça de 1 a 3 ingressos com orçamento suficiente para eles."""
        for participant, _ in inputs_for(Scenario.CONCENTRATED_DEMAND):
            self.assertTrue(1 <= participant.requested_quantity <= 3)
            self.assertGreaterEqual(
                participant.budget_cents,
                participant.requested_quantity * EVENT.price_cents,
            )

    def test_concentrated_demand_labels_four_coordinated_entries(self) -> None:
        """Marque A1 a A4 como coordenados e os demais como legítimos."""
        labels = [label for _, label in inputs_for(Scenario.CONCENTRATED_DEMAND)]
        self.assertEqual(
            [label.t1_profile for label in labels],
            ["A1", "A2", "A3", "A4", None, None],
        )
        self.assertEqual(
            [label.coordinated for label in labels],
            [True, True, True, True, False, False],
        )

    def test_shared_network_joins_two_legitimate_buyers(self) -> None:
        """Coloque os dois últimos compradores legítimos na mesma rede."""
        participants = inputs_for(Scenario.SHARED_NETWORK)
        networks = [inputs.network_label for inputs, _ in participants]
        self.assertEqual(networks[4], "rede-ficticia-compartilhada")
        self.assertEqual(networks[5], "rede-ficticia-compartilhada")
        self.assertEqual(len(set(networks[:4])), 4)
        self.assertFalse(any(label.coordinated for _, label in participants[4:]))

    def test_sustained_demand_splits_buyer_demand(self) -> None:
        """Divida a demanda de quatro do Revendedor em propostas de dois."""
        buyer, *background = [
            inputs for inputs, _ in inputs_for(Scenario.SUSTAINED_DEMAND)
        ]
        self.assertEqual(buyer.requested_quantity, 4)
        self.assertEqual(buyer.max_units_per_proposal, 2)
        self.assertEqual(buyer.budget_cents, 4 * EVENT.price_cents)
        for inputs in background:
            self.assertEqual(inputs.requested_quantity, 1)
            self.assertIsNone(inputs.max_units_per_proposal)

    def test_six_round_demand_keeps_margin_until_last_round(self) -> None:
        """Peça onze ingressos, dois por proposta, até a sexta rodada."""
        buyer = inputs_for(Scenario.SIX_ROUND_DEMAND)[0][0]
        self.assertEqual(SIX_ROUND_TARGET, 11)
        self.assertEqual(buyer.requested_quantity, SIX_ROUND_TARGET)
        self.assertEqual(buyer.max_units_per_proposal, SIX_ROUND_PROPOSAL_LIMIT)
        self.assertEqual(buyer.budget_cents, SIX_ROUND_TARGET * EVENT.price_cents)
