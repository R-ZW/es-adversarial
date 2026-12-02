"""Regras de aceitação de um pedido na venda."""

import re
from datetime import UTC, datetime, timedelta

from .models import RefusalReason

NETWORK_REVIEW_WINDOW = timedelta(seconds=60)
VERIFICATION_RESERVATION_DURATION = timedelta(seconds=60)


def utc_now() -> datetime:
    """Retorne o horário atual para as operações da bilheteria."""
    return datetime.now(UTC)


def verify_synthetic_holder(code: str | None) -> str | None:
    """Valide o formato aceito pelo verificador exclusivamente local."""
    if code is None:
        return None
    normalized_code = code.strip().lower()
    if re.fullmatch(r"titular-[a-z0-9_-]{1,32}", normalized_code) is None:
        return None
    return normalized_code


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
