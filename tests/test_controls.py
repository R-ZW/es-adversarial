"""Testes das regras fixas usadas como controle na comparação."""

from unittest.mock import patch

from agents.experiment import RoundRecord, start_experiment
from agents.rounds import advance_round
from agents.scenarios import (
    CheckoutPolicy,
    DecisionControl,
    DecisionSource,
    ExperimentConfig,
    Scenario,
)

from .test_rounds import RoundsTestCase, scripted_buyer, scripted_defender


class FixedControlTest(RoundsTestCase):
    """Um papel segue a regra fixa enquanto o outro decide."""

    def play(self, control: DecisionControl) -> list[RoundRecord]:
        """Avance três rodadas com o controle pedido a partir de D2."""
        config = ExperimentConfig(
            Scenario.CONCENTRATED_DEMAND, 42, CheckoutPolicy.D2,
            control=control,
        )
        run = start_experiment(self.event, config, self.root, rounds=3)
        with (
            patch("agents.rounds.decide_buyer", scripted_buyer),
            patch("agents.rounds.decide_defender", scripted_defender),
        ):
            return [advance_round(run) for _ in range(3)]

    def test_fixed_defender_keeps_initial_policy(self) -> None:
        """Mantenha a política inicial em todas as rodadas do controle."""
        records = self.play(DecisionControl.DEFENDER)
        self.assertEqual(
            [record["policy"] for record in records], ["D2", "D2", "D2"],
        )
        for record in records:
            defender = record["defender"]
            self.assertEqual(defender["source"], DecisionSource.CONTROL)
            self.assertEqual(defender["decision"]["policy"], "D2")
            self.assertEqual(defender["decision"]["signal"], "fixed_policy")

    def test_fixed_buyer_buys_margin_then_waits(self) -> None:
        """Compre a margem inteira e aguarde quando ela zera."""
        records = self.play(DecisionControl.BUYER)
        buyers = [record["buyer"] for record in records]
        self.assertTrue(all(
            buyer["source"] == DecisionSource.CONTROL for buyer in buyers
        ))
        self.assertEqual(buyers[0]["decision"]["action"], "buy")
        self.assertEqual(
            buyers[0]["decision"]["quantity"],
            buyers[0]["max_purchase_quantity"],
        )
        self.assertEqual(buyers[1]["decision"]["action"], "wait")
        self.assertEqual(
            [record["policy"] for record in records], ["D2", "D3", "D3"],
        )
