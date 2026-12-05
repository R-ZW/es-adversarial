"""Testes das vendas isoladas criadas para cada execução da simulação."""

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from agents.observations import observe_buyer, observe_defender
from agents.scenarios import CheckoutPolicy, ExperimentConfig, Scenario
from agents.sessions import (
    DATABASE_NAME,
    MANIFEST_NAME,
    ExperimentSession,
    create_session,
    load_session,
)
from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.domain.models import Event, OrderRequest


class ExperimentSessionTest(TestCase):
    """Banco próprio, ficha da execução e observações iniciais."""

    def setUp(self) -> None:
        """Prepare o diretório das execuções e um evento do catálogo."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.event = Event(
            uuid4().hex, "Festival de Rua",
            datetime(2026, 12, 6, 22, 0, tzinfo=UTC), 2500, 16, 4,
        )

    def create(
        self, scenario: Scenario = Scenario.SHARED_NETWORK,
        policy: CheckoutPolicy = CheckoutPolicy.D2,
        stock: int | None = None,
    ) -> ExperimentSession:
        """Crie uma execução com a semente usada na documentação."""
        config = ExperimentConfig(scenario, 42, policy, stock)
        return create_session(self.event, config, self.root)

    def test_creates_isolated_sale_with_initial_policy(self) -> None:
        """Crie banco, ficha, seis contas e a política inicial escolhida."""
        session = self.create()
        directory = self.root / session.id
        self.assertTrue((directory / DATABASE_NAME).is_file())
        self.assertTrue((directory / MANIFEST_NAME).is_file())
        self.assertEqual(len(session.participants), 6)
        self.assertEqual(session.config.initial_stock, 16)
        sale = observe_defender(session).sale
        self.assertEqual(sale.available_quantity, 16)
        self.assertTrue(sale.network_review_enabled)
        self.assertFalse(sale.holder_verification_required)

    def test_sessions_do_not_share_stock(self) -> None:
        """Mantenha o estoque de cada execução separado."""
        first, second = self.create(), self.create()
        self.assertNotEqual(first.sale_id, second.sale_id)
        participant = first.participants[0]
        CheckoutService(first.repository).place_order(OrderRequest(
            uuid4().hex, participant.account_id, first.sale_id, 2,
            participant.scenario_input.network_label,
        ))
        self.assertEqual(observe_defender(first).sale.available_quantity, 14)
        self.assertEqual(observe_defender(second).sale.available_quantity, 16)

    def test_reopens_session_from_manifest(self) -> None:
        """Reabra a mesma venda e a mesma configuração pelo ID."""
        session = self.create(policy=CheckoutPolicy.D3, stock=12)
        reopened = load_session(self.root, session.id)
        self.assertEqual(reopened.sale_id, session.sale_id)
        self.assertEqual(reopened.config, session.config)
        self.assertEqual(reopened.participants, session.participants)

    def test_rejects_invalid_or_missing_identifiers(self) -> None:
        """Recuse IDs fora do formato e execuções inexistentes."""
        with self.assertRaisesRegex(ValueError, "Identificador"):
            load_session(self.root, "../fora")
        with self.assertRaisesRegex(ValueError, "indisponível"):
            load_session(self.root, uuid4().hex)

    def test_rejects_stock_above_capacity(self) -> None:
        """Recuse um estoque inicial maior que a capacidade do evento."""
        with self.assertRaisesRegex(ValueError, "excede a capacidade"):
            self.create(stock=17)

    def test_sustained_demand_requires_enough_stock(self) -> None:
        """Exija estoque para a demanda do Revendedor e a de fundo."""
        with self.assertRaisesRegex(ValueError, "pelo menos 9 ingressos"):
            self.create(Scenario.SUSTAINED_DEMAND, stock=8)

    def test_six_round_demand_raises_the_quota(self) -> None:
        """Aplique a cota de onze e o limite de dois por proposta."""
        observation = observe_buyer(self.create(Scenario.SIX_ROUND_DEMAND))
        self.assertEqual(observation.sale.account_limit, 11)
        self.assertEqual(observation.max_units_per_proposal, 2)

    def test_observations_hide_evaluation_labels(self) -> None:
        """Mantenha os rótulos de avaliação fora do que os agentes leem."""
        session = self.create(Scenario.CONCENTRATED_DEMAND)
        for observation in (observe_buyer(session), observe_defender(session)):
            text = json.dumps(asdict(observation), default=str)
            self.assertNotIn("coordinated", text)
            self.assertNotIn("t1_profile", text)
