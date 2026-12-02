"""Contratos de persistência da bilheteria."""

from collections.abc import Callable
from datetime import datetime
from typing import Protocol

from ..domain.admissions import Admission, TicketPresentation
from ..domain.models import (
    Account,
    AdministrativeVerification,
    CatalogEntry,
    CheckoutControls,
    Event,
    Order,
    OrderRequest,
    ReviewDecision,
    ReviewDetails,
    SaleSession,
    Ticket,
    TicketTransfer,
    TransferRequest,
)


class AccountRepository(Protocol):
    """Operações de persistência de contas de compradores."""

    def add_account(self, account: Account) -> None:
        """Grave a conta e rejeite um nome de usuário já cadastrado."""
        ...

    def list_accounts(self) -> list[Account]:
        """Retorne as contas disponíveis para seleção."""
        ...


class CatalogRepository(Protocol):
    """Operações de persistência usadas pelo catálogo."""

    def add_event(self, event: Event) -> None:
        """Persista um evento cadastrado."""
        ...

    def list_events(self) -> list[CatalogEntry]:
        """Retorne os eventos e suas sessões abertas."""
        ...

    def open_manual_sale(self, event_id: str, sale_id: str) -> SaleSession:
        """Crie a venda manual ou devolva a sessão existente."""
        ...

    def set_network_review(self, sale_id: str, enabled: bool) -> None:
        """Ative ou desative a revisão de rede da venda."""
        ...

    def set_holder_verification(self, sale_id: str, required: bool) -> None:
        """Configure a exigência de verificação para a venda."""
        ...

    def set_nominal_tickets(self, sale_id: str, enabled: bool) -> None:
        """Configure a política de ingresso nominal da venda."""
        ...

    def set_checkout_controls(
        self, sale_id: str, controls: CheckoutControls, *,
        expected: CheckoutControls,
    ) -> None:
        """Troque os controles se a configuração observada ainda for atual."""
        ...


class OrderRepository(Protocol):
    """Operações que preservam a consistência dos pedidos e do saldo."""

    def process_order(
        self,
        request: OrderRequest,
        created_at: datetime,
    ) -> Order:
        """Grave o pedido e atualize o estoque na mesma transação."""
        ...

    def list_orders(self, account_id: str) -> list[Order]:
        """Retorne os pedidos pertencentes à conta consultada."""
        ...

    def get_order(self, account_id: str, order_id: str) -> Order:
        """Consulte o pedido da conta informada."""
        ...

    def complete_verification(
        self,
        account_id: str,
        order_id: str,
        holder_code: str | None,
        resolved_at: datetime,
        *,
        administrator_id: str | None = None,
    ) -> Order:
        """Processe o resultado da verificação de titular."""
        ...

    def list_administrative_verifications(
        self,
    ) -> list[AdministrativeVerification]:
        """Liste pedidos com reserva para conferência documental."""
        ...

    def list_review_orders(self) -> list[Order]:
        """Liste os pedidos que passaram pelo fluxo de revisão."""
        ...

    def get_review_details(self, order_id: str) -> ReviewDetails:
        """Consulte o sinal, a contestação e a decisão."""
        ...

    def get_appeal(self, account_id: str, order_id: str) -> str | None:
        """Consulte a contestação de um pedido da própria conta."""
        ...

    def submit_appeal(
        self,
        account_id: str,
        order_id: str,
        appeal_text: str,
        appealed_at: datetime,
    ) -> None:
        """Registre a contestação do pedido em análise."""
        ...

    def decide_review(
        self,
        order_id: str,
        decision: ReviewDecision,
        note: str,
        decided_at: datetime,
    ) -> Order:
        """Conclua a análise e devolva o pedido atualizado."""
        ...


class TicketRepository(Protocol):
    """Consultas e transferências de ingressos."""

    def list_tickets(self, holder_account_id: str) -> list[Ticket]:
        """Retorne os ingressos do titular consultado."""
        ...

    def list_order_tickets(
        self, account_id: str, order_id: str,
    ) -> list[Ticket]:
        """Liste os ingressos emitidos para o pedido da conta."""
        ...

    def list_transfer_recipients(
        self, source_account_id: str, *, require_document: bool = False,
    ) -> list[Account]:
        """Liste contas verificadas de outros titulares."""
        ...

    def transfer_ticket(
        self, request: TransferRequest, transferred_at: datetime,
        *, require_document: bool = False,
    ) -> TicketTransfer:
        """Registre ou recupere a transferência do ingresso."""
        ...

    def list_transfers(self, account_id: str | None) -> list[TicketTransfer]:
        """Liste as transferências da conta ou da bilheteria."""
        ...


class AdmissionRepository(Protocol):
    """Operações de apresentação do QR e confirmação de entrada."""

    def get_ticket_presentation(
        self, ticket_id: str, holder_account_id: str, now: datetime,
    ) -> TicketPresentation:
        """Consulte a apresentação do ingresso para a conta titular."""
        ...

    def admit_ticket(
        self, code: str, presenter_account_id: str,
        clock: Callable[[], datetime],
    ) -> Admission:
        """Valide o código e registre a entrada de forma atômica."""
        ...
