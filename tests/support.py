"""Banco temporário, relógio controlável e venda pronta para os testes."""

from datetime import UTC, datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.application.tickets import TicketService
from scalper_obliterator_3000.domain.models import (
    Account,
    Event,
    Order,
    OrderRequest,
    SaleSession,
    VerificationMethod,
)
from scalper_obliterator_3000.infrastructure.web_access import (
    SQLiteWebRepository,
)

SALE_START = datetime(2026, 12, 5, 18, 0, tzinfo=UTC)


class ManualClock:
    """Relógio parado que avança somente quando o teste pede."""

    def __init__(self, instant: datetime = SALE_START) -> None:
        """Guarde o instante inicial das operações do teste."""
        self.instant = instant

    def __call__(self) -> datetime:
        """Retorne o instante atual do teste."""
        return self.instant

    def advance(self, seconds: float) -> None:
        """Avance o relógio pelo intervalo informado."""
        self.instant += timedelta(seconds=seconds)


class TicketingTestCase(TestCase):
    """Base com banco SQLite novo, relógio parado e uma venda aberta."""

    capacity = 16
    account_limit = 4
    price_cents = 2500

    def setUp(self) -> None:
        """Crie o banco temporário, o evento e a venda do teste."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "ticketing.sqlite3"
        self.clock = ManualClock()
        self.repository = SQLiteWebRepository(
            self.database_path, clock=self.clock,
        )
        self.repository.initialize()
        self.sales = SalesService(self.repository)
        self.checkout = CheckoutService(self.repository, self.clock)
        self.tickets = TicketService(self.repository, self.clock)
        self.event = Event(
            uuid4().hex, "Festival de teste", SALE_START + timedelta(days=1),
            self.price_cents, self.capacity, self.account_limit,
        )
        self.repository.add_event(self.event)
        self.sale = self.sales.open_manual_sale(self.event.id)

    def add_buyer(self, username: str) -> Account:
        """Cadastre uma conta de comprador com o nome de usuário dado."""
        account = Account(uuid4().hex, username.title(), username)
        self.repository.add_account(account)
        return account

    def place_order(
        self, account: Account, quantity: int, network: str | None = None,
        *, method: VerificationMethod = VerificationMethod.SYNTHETIC,
    ) -> Order:
        """Envie um pedido novo da conta para a venda do teste."""
        return self.checkout.place_order(OrderRequest(
            uuid4().hex, account.id, self.sale.id, quantity, network, method,
        ))

    def current_sale(self) -> SaleSession:
        """Leia os saldos atuais da venda do teste."""
        for entry in self.sales.list_events():
            if entry.sale is not None and entry.sale.id == self.sale.id:
                return entry.sale
        raise AssertionError("Venda do teste não encontrada.")

    def ticket_count(self, account: Account) -> int:
        """Conte os ingressos que estão na carteira da conta."""
        return len(self.tickets.list_tickets(account.id))
