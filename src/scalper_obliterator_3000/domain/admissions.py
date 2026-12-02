"""Janela de apresentação e códigos rotativos do ingresso nominal."""

import hmac
import re
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum

ADMISSION_WINDOW_MINUTES = 30
QR_ROTATION_SECONDS = 30
_QR_PATTERN = re.compile(
    r"v1\.([0-9a-f]{32})\.(-?[0-9]{1,12})\.([0-9a-f]{64})"
)


class PresentationStatus(StrEnum):
    """Situações possíveis da apresentação do ingresso."""

    BEFORE_WINDOW = "before_window"
    AVAILABLE = "available"
    AFTER_WINDOW = "after_window"
    ADMITTED = "admitted"


@dataclass(frozen=True)
class TicketPresentation:
    """Disponibilidade do QR para a conta titular."""

    status: PresentationStatus
    opens_at: datetime
    closes_at: datetime
    code: str | None = None
    expires_at: datetime | None = None
    admitted_at: datetime | None = None


@dataclass(frozen=True)
class Admission:
    """Entrada registrada para um ingresso e seu titular atual."""

    ticket_id: str
    event_name: str
    admitted_at: datetime


def admission_window(starts_at: datetime) -> tuple[datetime, datetime]:
    """Calcule a abertura e o fechamento da janela em UTC."""
    start_utc = starts_at.astimezone(UTC)
    offset = timedelta(minutes=ADMISSION_WINDOW_MINUTES)
    return start_utc - offset, start_utc + offset


def presentation_slot(now: datetime) -> int:
    """Identifique o intervalo de rotação vigente."""
    return int(now.timestamp() // QR_ROTATION_SECONDS)


def presentation_expiry(slot: int, closes_at: datetime) -> datetime:
    """Limite a vigência do código ao fim da janela do evento."""
    rotation_at = datetime.fromtimestamp((slot + 1) * QR_ROTATION_SECONDS, UTC)
    return min(rotation_at, closes_at)


def sign_presentation(
    key: bytes, ticket_id: str, holder_account_id: str, slot: int,
) -> str:
    """Vincule o código ao ingresso, à conta titular e ao intervalo."""
    message = f"v1.{ticket_id}.{holder_account_id}.{slot}".encode("utf-8")
    return hmac.digest(key, message, "sha256").hex()


def parse_presentation(code: str) -> tuple[str, int, str]:
    """Leia a representação textual do QR emitido pela bilheteria."""
    match = _QR_PATTERN.fullmatch(code.strip())
    if match is None:
        raise ValueError("Código QR inválido.")
    ticket_id, slot, signature = match.groups()
    return ticket_id, int(slot), signature
