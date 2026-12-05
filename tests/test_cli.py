"""Testes dos comandos da CLI que funcionam sem a chave Groq."""

import json
import sys
from contextlib import redirect_stderr, redirect_stdout
from datetime import UTC, datetime
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from uuid import uuid4

from agents.experiment import start_experiment
from agents.scenarios import ExperimentConfig, Scenario
from main import main
from scalper_obliterator_3000.domain.models import Event
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)


class CliTest(TestCase):
    """Catálogo, histórico e exportação pela linha de comando."""

    def setUp(self) -> None:
        """Use um diretório de dados vazio em cada teste."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.data_directory = Path(directory.name)

    def run_cli(self, *arguments: str) -> tuple[int, str, str]:
        """Execute a CLI e devolva o código de saída e as duas saídas."""
        stdout, stderr = StringIO(), StringIO()
        argv = ["main.py", "--data-dir", str(self.data_directory), *arguments]
        with (
            patch.object(sys, "argv", argv),
            redirect_stdout(stdout),
            redirect_stderr(stderr),
        ):
            try:
                code = main()
            except SystemExit as exit_request:
                code = exit_request.code
        return code, stdout.getvalue(), stderr.getvalue()

    def load_catalog(self) -> None:
        """Carregue os exemplos no banco que a CLI lê."""
        repository = SQLiteTicketingRepository(
            self.data_directory / "ticketing-demo.sqlite3",
        )
        repository.initialize()
        repository.load_demo_data()

    def start_run(self) -> str:
        """Crie uma execução sem rodadas e devolva o seu ID."""
        event = Event(
            uuid4().hex, "Festival de Rua",
            datetime(2026, 12, 6, 22, 0, tzinfo=UTC), 2500, 16, 4,
        )
        run = start_experiment(
            event, ExperimentConfig(Scenario.SHARED_NETWORK, 42),
            self.data_directory / "experiments", rounds=2,
        )
        return run.session.id

    def test_list_events_asks_for_demo_catalog(self) -> None:
        """Peça a carga dos exemplos quando o catálogo não existe."""
        code, _, error = self.run_cli("list-events")
        self.assertEqual(code, 1)
        self.assertIn("Carregue os exemplos", error)

    def test_list_events_shows_demo_sales(self) -> None:
        """Liste os dois eventos de demonstração com a capacidade."""
        self.load_catalog()
        code, output, _ = self.run_cli("list-events")
        self.assertEqual(code, 0)
        self.assertIn("Festival de Rua · Demo D2 · 16 lugares", output)
        self.assertIn("Festival de Rua · Demo D3 · 16 lugares", output)

    def test_start_requires_listed_event(self) -> None:
        """Recuse um evento que não aparece em list-events."""
        self.load_catalog()
        code, _, error = self.run_cli(
            "start", "--event", "inexistente", "--scenario", "shared_network",
        )
        self.assertEqual(code, 1)
        self.assertIn("list-events", error)

    def test_rejects_non_positive_rounds(self) -> None:
        """Recuse --rounds 0 antes de criar a execução."""
        code, _, error = self.run_cli(
            "start", "--event", "x", "--scenario", "shared_network",
            "--rounds", "0",
        )
        self.assertEqual(code, 2)
        self.assertIn("inteiro positivo", error)

    def test_history_rejects_invalid_identifier(self) -> None:
        """Recuse um ID de execução fora do formato."""
        code, _, error = self.run_cli("history", "nao-e-um-id")
        self.assertEqual(code, 1)
        self.assertIn("Identificador de execução inválido", error)

    def test_history_json_lists_configuration(self) -> None:
        """Mostre a configuração e as rodadas no histórico em JSON."""
        run_id = self.start_run()
        code, output, _ = self.run_cli("history", run_id, "--json")
        self.assertEqual(code, 0)
        history = json.loads(output)
        self.assertEqual(history["run_id"], run_id)
        self.assertEqual(history["round_limit"], 2)
        self.assertEqual(history["config"]["scenario"], "shared_network")
        self.assertEqual(history["rounds"], [])

    def test_export_writes_json_evidence(self) -> None:
        """Grave a evidência em .json e recuse outra extensão."""
        run_id = self.start_run()
        code, _, error = self.run_cli(
            "export", run_id, "--output", str(self.data_directory / "e.txt"),
        )
        self.assertEqual(code, 1)
        self.assertIn(".json", error)
        destination = self.data_directory / "evidencia.json"
        code, _, _ = self.run_cli("export", run_id, "--output", str(destination))
        self.assertEqual(code, 0)
        evidence = json.loads(destination.read_text(encoding="utf-8"))
        self.assertEqual(evidence["run_id"], run_id)
        self.assertEqual(evidence["completed_rounds"], [])
