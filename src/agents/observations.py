"""Projeções do estado da venda para os papéis do experimento."""

from dataclasses import dataclass
from datetime import datetime

from scalper_obliterator_3000.domain.models import (
    CheckoutControls,
    Event,
    Order,
    OrderStatus,
    RefusalReason,
    ReviewDecision,
    SaleSession,
)

from .sessions import ExperimentSession


@dataclass(frozen=True)
class PublicSale:
    """Informações do catálogo e regras públicas da venda."""

    event_name: str
    starts_at: datetime
    price_cents: int
    initial_capacity: int
    available_quantity: int
    account_limit: int
    network_review_enabled: bool
    holder_verification_required: bool

    @property
    def checkout_controls(self) -> CheckoutControls:
        """Retorne a combinação de controles observada na venda."""
        return CheckoutControls(
            self.network_review_enabled, self.holder_verification_required,
        )


@dataclass(frozen=True)
class OrderOutcome:
    """Resultado observável de um pedido de compra."""

    order_id: str
    quantity: int
    status: OrderStatus
    refusal_reason: RefusalReason | None


@dataclass(frozen=True)
class BuyerObservation:
    """Catálogo, recursos disponíveis e resultados do próprio comprador."""

    session_id: str
    sale: PublicSale
    requested_quantity: int
    remaining_budget_cents: int
    orders: tuple[OrderOutcome, ...]
    max_units_per_proposal: int | None = None


@dataclass(frozen=True)
class ReviewSignal:
    """Tentativa relacionada, sinal de contestação e decisão administrativa."""

    matching_order_id: str
    has_appeal: bool
    decision: ReviewDecision | None


@dataclass(frozen=True)
class DefenderOrder:
    """Tentativa associada a um participante fictício da sessão."""

    participant_id: str
    outcome: OrderOutcome
    review: ReviewSignal | None


@dataclass(frozen=True)
class DefenderObservation:
    """Estoque, tentativas e sinais operacionais à disposição da defesa."""

    session_id: str
    sale: PublicSale
    reserved_quantity: int
    sold_quantity: int
    verification_count: int
    orders: tuple[DefenderOrder, ...]


def observe_buyer(session: ExperimentSession) -> BuyerObservation:
    """Projete o catálogo e os pedidos da conta associada ao comprador."""
    event, sale = _get_sale(session)
    buyer = session.buyer
    orders = _participant_orders(session, buyer.account_id)
    spent = sum(
        order.total_cents for order in orders
        if order.status is OrderStatus.CONFIRMED
    )
    return BuyerObservation(
        session_id=f"{session.id}:buyer",
        sale=_public_sale(event, sale),
        requested_quantity=buyer.scenario_input.requested_quantity,
        remaining_budget_cents=max(
            0, buyer.scenario_input.budget_cents - spent,
        ),
        orders=tuple(_outcome(order) for order in orders),
        max_units_per_proposal=buyer.scenario_input.max_units_per_proposal,
    )


def observe_defender(session: ExperimentSession) -> DefenderObservation:
    """Projete tentativas e sinais de revisão visíveis à administração."""
    event, sale = _get_sale(session)
    orders = sorted(
        (
            order
            for participant in session.participants
            for order in _participant_orders(session, participant.account_id)
        ),
        key=lambda order: (order.created_at, order.request.id),
    )
    reviews = {}
    for order in session.repository.list_review_orders():
        if order.request.sale_id != session.sale_id:
            continue
        order_id = order.request.id
        details = session.repository.get_review_details(order_id)
        reviews[order_id] = ReviewSignal(
            matching_order_id=details.matching_order.request.id,
            has_appeal=details.appealed_at is not None,
            decision=details.decision,
        )
    return DefenderObservation(
        session_id=f"{session.id}:defender",
        sale=_public_sale(event, sale),
        reserved_quantity=sale.reserved_quantity,
        sold_quantity=sale.sold_quantity,
        verification_count=sale.verification_count,
        orders=tuple(
            DefenderOrder(
                order.request.account_id, _outcome(order),
                reviews.get(order.request.id),
            )
            for order in orders
        ),
    )


def _participant_orders(
    session: ExperimentSession, account_id: str,
) -> tuple[Order, ...]:
    """Consulte os pedidos da conta dentro da venda da execução."""
    return tuple(
        order for order in session.repository.list_orders(account_id)
        if order.request.sale_id == session.sale_id
    )


def _get_sale(session: ExperimentSession) -> tuple[Event, SaleSession]:
    """Leia a venda associada à sessão no catálogo isolado."""
    for entry in session.repository.list_events():
        if entry.sale is not None and entry.sale.id == session.sale_id:
            return entry.event, entry.sale
    raise ValueError("Venda da execução indisponível.")


def _public_sale(event: Event, sale: SaleSession) -> PublicSale:
    """Represente preço, saldo e políticas visíveis no checkout."""
    return PublicSale(
        event.name, event.starts_at, event.price_cents, sale.initial_capacity,
        sale.available_quantity, sale.account_limit,
        sale.network_review_enabled, sale.holder_verification_required,
    )


def _outcome(order: Order) -> OrderOutcome:
    """Extraia o resultado exibido sem os campos internos da solicitação."""
    return OrderOutcome(
        order.request.id, order.request.quantity, order.status,
        order.refusal_reason,
    )
