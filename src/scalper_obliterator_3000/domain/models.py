"""Modelos de contas, eventos, vendas, pedidos e ingressos."""

import re
from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum

from .networks import (
    IP_LABEL_PREFIX,
    fictional_network_label,
    ip_network_label,
)


@dataclass(frozen=True)
class Account:
    """Conta local de comprador com identificador estável."""

    id: str
    display_name: str
    username: str

    def __post_init__(self) -> None:
        """Valide o nome de exibição e o nome de usuário."""
        if not self.display_name.strip() or len(self.display_name) > 80:
            raise ValueError("Informe um nome com até 80 caracteres.")
        if not re.fullmatch(r"[a-z0-9_-]{3,30}", self.username):
            raise ValueError(
                "Use de 3 a 30 letras sem acento, números, "
                "hífens ou sublinhados no nome de usuário."
            )


@dataclass(frozen=True)
class Event:
    """Evento com data, preço de face e regras iniciais de venda."""

    id: str
    name: str
    starts_at: datetime
    price_cents: int
    capacity: int
    account_limit: int = 4

    def __post_init__(self) -> None:
        """Rejeite dados inválidos antes de cadastrar o evento."""
        if not self.name.strip():
            raise ValueError("Informe o nome do evento.")
        if self.price_cents < 0:
            raise ValueError("O preço de face deve ser maior ou igual a zero.")
        if self.capacity < 1:
            raise ValueError(
                "A capacidade deve ser de pelo menos um ingresso."
            )
        if self.account_limit < 1:
            raise ValueError(
                "O limite por conta deve ser de pelo menos um ingresso."
            )


@dataclass(frozen=True)
class CheckoutControls:
    """Configuração dos controles aplicados aos próximos pedidos."""

    network_review_enabled: bool
    holder_verification_required: bool


@dataclass(frozen=True)
class SaleSession:
    """Sessão com estoque próprio e a cota aplicada na abertura."""

    id: str
    event_id: str
    initial_capacity: int
    available_quantity: int
    account_limit: int
    network_review_enabled: bool = False
    holder_verification_required: bool = False
    reserved_quantity: int = 0
    verification_count: int = 0
    nominal_tickets_enabled: bool = False

    @property
    def sold_quantity(self) -> int:
        """Calcule os ingressos vendidos a partir dos saldos."""
        return (
            self.initial_capacity
            - self.available_quantity
            - self.reserved_quantity
        )


@dataclass(frozen=True)
class CatalogEntry:
    """Evento acompanhado de sua sessão de venda, quando aberta."""

    event: Event
    sale: SaleSession | None


class OrderStatus(StrEnum):
    """Estados do pedido após o processamento da compra."""

    CONFIRMED = "confirmed"
    REFUSED = "refused"
    IN_REVIEW = "in_review"
    AWAITING_VERIFICATION = "awaiting_verification"


class RefusalReason(StrEnum):
    """Motivos de recusa aplicáveis ao checkout."""

    ACCOUNT_LIMIT = "account_limit"
    INSUFFICIENT_STOCK = "insufficient_stock"
    REVIEW_REJECTED = "review_rejected"
    HOLDER_LIMIT = "holder_limit"
    VERIFICATION_FAILED = "verification_failed"
    RESERVATION_EXPIRED = "reservation_expired"


class VerificationMethod(StrEnum):
    """Forma de concluir uma verificação exigida no pedido."""

    SYNTHETIC = "synthetic"
    ADMINISTRATIVE = "administrative"


@dataclass(frozen=True)
class OrderRequest:
    """Solicitação de compra com identificador estável no reenvio."""

    id: str
    account_id: str
    sale_id: str
    quantity: int
    network_label: str | None = None
    verification_method: VerificationMethod = VerificationMethod.SYNTHETIC

    def __post_init__(self) -> None:
        """Valide a quantidade representável pelo banco."""
        if type(self.quantity) is not int or not 1 <= self.quantity < 2**63:
            raise ValueError("Informe uma quantidade inteira positiva.")
        if self.network_label is not None:
            label = self.network_label.strip().lower()
            if label.startswith(IP_LABEL_PREFIX):
                network_label = ip_network_label(label[len(IP_LABEL_PREFIX):])
            else:
                network_label = fictional_network_label(label)
            object.__setattr__(self, "network_label", network_label)


@dataclass(frozen=True)
class Order:
    """Resultado persistido de uma tentativa de compra."""

    request: OrderRequest
    unit_price_cents: int
    status: OrderStatus
    refusal_reason: RefusalReason | None
    created_at: datetime
    network_review_enabled: bool = False
    holder_verification_required: bool = False
    reservation_expires_at: datetime | None = None

    @property
    def total_cents(self) -> int:
        """Calcule o valor solicitado em centavos."""
        return self.unit_price_cents * self.request.quantity


@dataclass(frozen=True)
class AdministrativeVerification:
    """Pedido sujeito à conferência documental e seu resultado."""

    order: Order
    administrator_id: str | None
    verified: bool | None
    decided_at: datetime | None


@dataclass(frozen=True)
class Ticket:
    """Ingresso emitido para uma unidade de um pedido confirmado."""

    id: str
    order_id: str
    event_id: str
    holder_account_id: str
    unit_number: int
    face_value_cents: int = 0
    is_nominal: bool = False
    holder_verified: bool = False
    already_transferred: bool = False
    is_admitted: bool = False


@dataclass(frozen=True)
class TransferRequest:
    """Solicitação de transferência com identificação para reenvio."""

    id: str
    ticket_id: str
    source_account_id: str
    destination_account_id: str


@dataclass(frozen=True)
class TicketTransfer:
    """Transferência concluída e registrada pelo valor de face."""

    request: TransferRequest
    face_value_cents: int
    transferred_at: datetime
    event_id: str


class ReviewDecision(StrEnum):
    """Decisões disponíveis à administração de uma revisão."""

    APPROVE = "approve"
    REJECT = "reject"


@dataclass(frozen=True)
class ReviewDetails:
    """Sinal observado, contestação e decisão registradas na revisão."""

    matching_order: Order
    appeal_text: str | None
    appealed_at: datetime | None
    decision: ReviewDecision | None
    decision_note: str | None
    decided_at: datetime | None
