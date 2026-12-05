"""Testes da carga de exemplos e das migrações do banco da bilheteria."""

import sqlite3
from contextlib import closing
from datetime import UTC, datetime, time, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.domain.models import Account
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)

REFERENCE = datetime(2026, 12, 5, 15, 0, tzinfo=UTC)
SCHEMA_VERSION = 10


class DemoDataTest(TestCase):
    """Vendas D2 e D3 e contas fictícias da demonstração."""

    def setUp(self) -> None:
        """Crie o banco de demonstração em um diretório temporário."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "ticketing-demo.sqlite3"
        self.repository = self.open_repository()

    def open_repository(self) -> SQLiteTicketingRepository:
        """Abra o banco e aplique o esquema com o relógio fixo."""
        repository = SQLiteTicketingRepository(
            self.database_path, clock=lambda: REFERENCE,
        )
        repository.initialize()
        return repository

    def test_loads_examples_only_once(self) -> None:
        """Informe a primeira carga e reconheça a carga repetida."""
        self.assertTrue(self.repository.load_demo_data())
        self.assertFalse(self.repository.load_demo_data())
        self.assertEqual(len(SalesService(self.repository).list_events()), 2)

    def test_creates_d2_and_d3_sales(self) -> None:
        """Abra D2 com revisão por rede e D3 com verificação de titular."""
        self.repository.load_demo_data()
        sales = {
            entry.event.name: entry
            for entry in SalesService(self.repository).list_events()
        }
        d2 = sales["Festival de Rua · Demo D2"]
        d3 = sales["Festival de Rua · Demo D3"]
        for entry in (d2, d3):
            assert entry.sale is not None
            self.assertEqual(entry.event.price_cents, 2500)
            self.assertEqual(entry.sale.available_quantity, 16)
            self.assertEqual(entry.sale.account_limit, 4)
            self.assertTrue(entry.sale.network_review_enabled)
        assert d2.sale is not None and d3.sale is not None
        self.assertFalse(d2.sale.holder_verification_required)
        self.assertTrue(d3.sale.holder_verification_required)

    def test_schedules_events_for_the_next_day(self) -> None:
        """Marque os eventos para as 19h do dia seguinte à carga."""
        self.repository.load_demo_data()
        expected_day = REFERENCE.astimezone().date() + timedelta(days=1)
        for entry in SalesService(self.repository).list_events():
            self.assertEqual(entry.event.starts_at.date(), expected_day)
            self.assertEqual(entry.event.starts_at.time(), time(19))

    def test_creates_the_four_demo_buyers(self) -> None:
        """Cadastre Ana, Bruno, Lia e Noel com nomes de usuário fixos."""
        self.repository.load_demo_data()
        usernames = [
            account.username for account in self.repository.list_accounts()
        ]
        self.assertEqual(
            usernames, ["demo-ana", "demo-bruno", "demo-lia", "demo-noel"],
        )

    def test_reports_username_already_in_use(self) -> None:
        """Explique o conflito quando outra conta já usa um nome fictício."""
        self.repository.add_account(
            Account(uuid4().hex, "Outra Ana", "demo-ana"),
        )
        with self.assertRaisesRegex(ValueError, "@demo-ana"):
            self.repository.load_demo_data()

    def test_reopening_keeps_schema_and_data(self) -> None:
        """Reabra o banco sem repetir migrações nem perder os exemplos."""
        self.repository.load_demo_data()
        reopened = self.open_repository()
        self.assertEqual(len(SalesService(reopened).list_events()), 2)
        with closing(sqlite3.connect(self.database_path)) as connection:
            version = connection.execute("PRAGMA user_version").fetchone()[0]
        self.assertEqual(version, SCHEMA_VERSION)
