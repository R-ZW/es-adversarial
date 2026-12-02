"""Casos de uso de credenciais e sessões da interface web."""

from hashlib import sha256
from secrets import token_urlsafe
from time import time
from typing import Protocol

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from ..domain.access import AccessRole, WebIdentity, WebSession
from ..domain.models import Account
from .accounts import new_account

SESSION_SECONDS = 8 * 60 * 60
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128


class AccessRepository(Protocol):
    """Operações que persistem credenciais e sessões."""

    def create_credentials(
        self, account: Account, role: AccessRole, password_hash: str,
    ) -> None:
        """Grave uma conta e suas credenciais em conjunto."""

    def link_buyer(self, username: str, password_hash: str) -> None:
        """Vincule credenciais a uma conta de comprador existente."""

    def find_credentials(
        self, username: str,
    ) -> tuple[WebIdentity, str] | None:
        """Consulte a identidade e o hash associado ao nome de usuário."""

    def find_session(self, token_hash: str, now: int) -> WebSession | None:
        """Consulte uma sessão vigente."""

    def replace_session(
        self,
        previous_hash: str | None,
        token_hash: str,
        session: WebSession | None,
        now: int,
        expires_at: int,
    ) -> None:
        """Remova a sessão anterior e, quando houver, grave a próxima."""


class SessionExpired(ValueError):
    """Sessão inválida ou já encerrada durante a operação."""


class AccessService:
    """Valide a identidade e controle as sessões no servidor."""

    def __init__(self, repository: AccessRepository) -> None:
        """Use o repositório informado para credenciais e sessões."""
        self.repository = repository
        self.hasher = PasswordHasher()
        self.dummy_hash = self.hasher.hash(token_urlsafe(32))

    def register_buyer(
        self, display_name: str, username: str, password: str,
    ) -> None:
        """Cadastre um comprador com uma senha validada."""
        account = new_account(display_name, username)
        self.repository.create_credentials(
            account, AccessRole.BUYER, self._hash_password(password),
        )

    def create_first_admin(self, username: str, password: str) -> None:
        """Cadastre o primeiro administrador como uma conta própria."""
        account = new_account(username, username)
        self.repository.create_credentials(
            account, AccessRole.ADMIN, self._hash_password(password),
        )

    def link_buyer(self, username: str, password: str) -> None:
        """Associe credenciais a uma conta anterior à interface web."""
        self.repository.link_buyer(
            username.strip().lower(), self._hash_password(password),
        )

    def authenticate(self, username: str, password: str) -> WebIdentity | None:
        """Confira a senha e obtenha o papel a partir do banco."""
        if len(password) > MAX_PASSWORD_LENGTH:
            return None
        credentials = self.repository.find_credentials(
            username.strip().lower(),
        )
        password_hash = credentials[1] if credentials else self.dummy_hash
        try:
            self.hasher.verify(password_hash, password)
        except (InvalidHashError, VerificationError):
            return None
        return credentials[0] if credentials else None

    def load_session(self, token: str | None) -> WebSession | None:
        """Resolva o identificador opaco para uma sessão vigente."""
        if token is None or len(token) != 43:
            return None
        return self.repository.find_session(_token_hash(token), int(time()))

    def start_session(
        self, previous_token: str | None, identity: WebIdentity | None = None,
    ) -> tuple[str, WebSession]:
        """Crie um identificador novo e invalide a sessão anterior."""
        token = token_urlsafe(32)
        session = WebSession(token_urlsafe(32), identity)
        now = int(time())
        self.repository.replace_session(
            _token_hash(previous_token) if previous_token else None,
            _token_hash(token), session, now, now + SESSION_SECONDS,
        )
        return token, session

    def close_session(self, token: str) -> None:
        """Encerre a sessão no servidor."""
        now = int(time())
        self.repository.replace_session(_token_hash(token), "", None, now, now)

    def _hash_password(self, password: str) -> str:
        """Valide o comprimento e derive o hash Argon2id."""
        if not MIN_PASSWORD_LENGTH <= len(password) <= MAX_PASSWORD_LENGTH:
            raise ValueError(
                f"Use uma senha de {MIN_PASSWORD_LENGTH} a "
                f"{MAX_PASSWORD_LENGTH} caracteres."
            )
        return self.hasher.hash(password)


def _token_hash(token: str) -> str:
    """Gere o identificador armazenado no SQLite."""
    return sha256(token.encode("utf-8")).hexdigest()
