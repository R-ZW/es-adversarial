"""Identidade e sessão usadas para autorizar o acesso à bilheteria web."""

from dataclasses import dataclass
from enum import StrEnum


class AccessRole(StrEnum):
    """Papéis autenticados na bilheteria."""

    BUYER = "buyer"
    ADMIN = "admin"


@dataclass(frozen=True)
class WebIdentity:
    """Identidade obtida no servidor para uma sessão autenticada."""

    role: AccessRole
    account_id: str | None
    display_name: str


@dataclass(frozen=True)
class WebSession:
    """Sessão do servidor com proteção para os formulários."""

    csrf_token: str
    identity: WebIdentity | None
