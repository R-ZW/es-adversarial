"""Casos de uso de apresentação e validação na entrada."""

from collections.abc import Callable
from datetime import datetime

from ..domain.admissions import Admission, TicketPresentation
from ..domain.policies import utc_now
from .ports import AdmissionRepository


class AdmissionService:
    """Controle de apresentação do ingresso e uso único na entrada."""

    def __init__(
        self,
        repository: AdmissionRepository,
        clock: Callable[[], datetime] = utc_now,
    ) -> None:
        """Receba o repositório de entrada e o relógio da bilheteria."""
        self.repository = repository
        self.clock = clock

    def get_ticket_presentation(
        self, ticket_id: str, holder_account_id: str,
    ) -> TicketPresentation:
        """Consulte a janela e o código da conta titular."""
        return self.repository.get_ticket_presentation(
            ticket_id, holder_account_id, self.clock(),
        )

    def admit_ticket(self, code: str, presenter_account_id: str) -> Admission:
        """Valide o código apresentado e registre a entrada."""
        return self.repository.admit_ticket(
            code, presenter_account_id, self.clock(),
        )
