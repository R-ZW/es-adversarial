"""Regras de aceitação de um pedido na venda."""

from datetime import timedelta

from .models import RefusalReason

NETWORK_REVIEW_WINDOW = timedelta(seconds=60)


def evaluate_order(
    *,
    requested_quantity: int,
    purchased_quantity: int,
    account_limit: int,
    available_quantity: int,
) -> RefusalReason | None:
    """Determine se a quantidade pedida excede a cota ou o estoque."""
    if purchased_quantity + requested_quantity > account_limit:
        return RefusalReason.ACCOUNT_LIMIT
    if requested_quantity > available_quantity:
        return RefusalReason.INSUFFICIENT_STOCK
    return None
