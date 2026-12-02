"""Formatação de valores para a interface da bilheteria."""

import re
from decimal import Decimal

from ..domain.models import Order, OrderStatus, RefusalReason
from ..domain.networks import IP_LABEL_PREFIX


def format_reais(price_cents: int) -> str:
    """Exiba um valor em reais a partir de centavos inteiros."""
    reais, cents = divmod(price_cents, 100)
    return f"R$ {reais},{cents:02d}"


def parse_price_cents(price_text: str) -> int:
    """Converta o preço de face em centavos sem arredondamento."""
    price_text = price_text.strip()
    if not re.fullmatch(r"[0-9]{1,12}(?:[,.][0-9]{1,2})?", price_text):
        raise ValueError(
            "Informe um preço de face válido, como 49,90 ou 0,00."
        )
    return int(Decimal(price_text.replace(",", ".")) * 100)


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


def format_shared_network(label: str | None) -> tuple[str, str]:
    """Descreva o sinal de rede para a revisão administrativa."""
    if label and label.startswith(IP_LABEL_PREFIX):
        return "IP compartilhado", label[len(IP_LABEL_PREFIX):]
    return "Rede fictícia compartilhada", label or "Indisponível"
