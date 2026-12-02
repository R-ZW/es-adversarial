"""Modelos do catálogo de eventos e das sessões de venda."""

from dataclasses import dataclass
from datetime import datetime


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
class SaleSession:
    """Sessão com estoque próprio e a cota aplicada na abertura."""

    id: str
    event_id: str
    initial_capacity: int
    available_quantity: int
    account_limit: int


@dataclass(frozen=True)
class CatalogEntry:
    """Evento acompanhado de sua sessão de venda, quando aberta."""

    event: Event
    sale: SaleSession | None
