"""Formatação de valores para a interface da bilheteria."""

from ..domain.models import Order, OrderStatus, RefusalReason


def format_reais(price_cents: int) -> str:
    """Exiba um valor em reais a partir de centavos inteiros."""
    reais, cents = divmod(price_cents, 100)
    return f"R$ {reais},{cents:02d}"


def format_order_status(order: Order) -> str:
    """Descreva o resultado sem expor o sinal interno de revisão."""
    if order.status is OrderStatus.CONFIRMED:
        return "Compra confirmada"
    if order.status is OrderStatus.IN_REVIEW:
        return "Compra em análise"
    if order.status is OrderStatus.AWAITING_VERIFICATION:
        return "Aguardando verificação de titular"
    if order.refusal_reason is RefusalReason.ACCOUNT_LIMIT:
        return "Pedido recusado por exceder o limite da conta"
    if order.refusal_reason is RefusalReason.INSUFFICIENT_STOCK:
        return "Pedido recusado por falta de ingressos"
    if order.refusal_reason is RefusalReason.HOLDER_LIMIT:
        return "Limite do titular atingido"
    if order.refusal_reason is RefusalReason.VERIFICATION_FAILED:
        return "Não foi possível verificar o titular"
    if order.refusal_reason is RefusalReason.RESERVATION_EXPIRED:
        return "Reserva expirada"
    return "Pedido recusado após análise"
