"""Casos de uso para o cadastro e a seleção de compradores."""

from uuid import uuid4

from ..domain.models import Account
from .ports import AccountRepository


class AccountService:
    """Serviço de cadastro e consulta de contas de compradores."""

    def __init__(self, repository: AccountRepository) -> None:
        """Receba o repositório usado para armazenar as contas."""
        self.repository = repository

    def register_buyer(self, display_name: str, username: str) -> Account:
        """Valide e cadastre uma conta com identificador próprio."""
        account = new_account(display_name, username)
        self.repository.add_account(account)
        return account

    def list_buyers(self) -> list[Account]:
        """Liste as contas de comprador disponíveis para seleção."""
        return self.repository.list_accounts()


def new_account(display_name: str, username: str) -> Account:
    """Crie uma conta normalizada com um identificador próprio."""
    return Account(
        id=uuid4().hex,
        display_name=display_name.strip(),
        username=username.strip().lower(),
    )
