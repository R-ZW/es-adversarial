"""Seleção, confirmação e histórico de transferências da bilheteria."""

from uuid import uuid4

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from ...application.accounts import AccountService
from ...application.sales import SalesService
from ...application.tickets import TicketService
from ...domain.access import AccessRole
from ...domain.models import Account, Event, Ticket, TransferRequest
from ...infrastructure.web_access import SQLiteWebRepository
from .access import AccessPages
from .forms import form_text


class TransferPages:
    """Ligue a carteira aos casos de uso de transferência oficial."""

    def __init__(
        self, access: AccessPages, accounts: AccountService,
        sales: SalesService, tickets: TicketService,
        drafts: SQLiteWebRepository,
    ) -> None:
        """Receba os serviços e o repositório de resumos de transferência."""
        self.access = access
        self.accounts = accounts
        self.sales = sales
        self.tickets = tickets
        self.drafts = drafts

    def select(self, request: Request) -> Response:
        """Mostre as contas aptas a receber o ingresso do titular."""
        account_id = self.access.require_buyer(request)
        ticket_id = request.path_params["ticket_id"]
        ticket = self._eligible_ticket(account_id, ticket_id)
        return self.access.page(
            request, "transfers/select.html",
            {
                "ticket": ticket,
                "event": self._events()[ticket.event_id],
                "recipients": self._recipients(account_id),
            },
        )

    async def prepare(self, request: Request) -> Response:
        """Registre o ingresso e o destinatário escolhidos para revisão."""
        account_id = await run_in_threadpool(
            self.access.require_buyer, request,
        )
        form = await self.access.verified_form(request)
        ticket_id = request.path_params["ticket_id"]
        await run_in_threadpool(self._eligible_ticket, account_id, ticket_id)
        destination_id = form_text(form, "destination_id")
        recipients = await run_in_threadpool(self._recipients, account_id)
        if destination_id not in recipients:
            raise HTTPException(422, "Selecione uma conta elegível.")
        draft = TransferRequest(
            uuid4().hex, ticket_id, account_id, destination_id,
        )
        await run_in_threadpool(self.drafts.add_transfer_draft, draft)
        return self._summary_redirect(request, draft.id)

    def summary(self, request: Request) -> Response:
        """Exiba o resumo ou o registro concluído da solicitação."""
        draft = self._draft_for(request)
        transfers = self.tickets.list_transfers(draft.source_account_id)
        completed = next(
            (item for item in transfers if item.request == draft),
            None,
        )
        if completed is not None:
            event_id = completed.event_id
            face_value_cents = completed.face_value_cents
            recipients = self._accounts()
        else:
            ticket = self._eligible_ticket(
                draft.source_account_id, draft.ticket_id,
            )
            event_id = ticket.event_id
            face_value_cents = ticket.face_value_cents
            recipients = self._recipients(draft.source_account_id)
            if draft.destination_account_id not in recipients:
                raise HTTPException(
                    409, "O destinatário deixou de ser elegível.",
                )
        return self.access.page(
            request, "transfers/summary.html",
            {
                "draft": draft,
                "event": self._events()[event_id],
                "recipient": recipients[draft.destination_account_id],
                "face_value_cents": face_value_cents,
                "completed": completed,
            },
        )

    async def confirm(self, request: Request) -> Response:
        """Aplique o repasse com o identificador mostrado no resumo."""
        draft = await run_in_threadpool(self._draft_for, request)
        await self.access.verified_form(request)
        try:
            await run_in_threadpool(
                self.tickets.transfer_ticket, draft,
                require_document=not self.access.is_demo,
            )
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        return self._summary_redirect(request, draft.id)

    def history(self, request: Request) -> Response:
        """Mostre o histórico de repasses à administração."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self.access.page(
            request, "transfers/history.html",
            {
                "transfers": self.tickets.list_transfers(),
                "accounts": self._accounts(),
                "events": self._events(),
            },
        )

    def _eligible_ticket(self, account_id: str, ticket_id: str) -> Ticket:
        """Localize o ingresso do titular e verifique as regras do resumo."""
        ticket = next(
            (item for item in self.tickets.list_tickets(account_id)
             if item.id == ticket_id),
            None,
        )
        if ticket is None:
            raise HTTPException(404, "Ingresso indisponível para esta conta.")
        if not ticket.is_nominal or not ticket.holder_verified:
            raise HTTPException(
                409, "O repasse exige ingresso nominal e titular verificado.",
            )
        if ticket.is_admitted:
            raise HTTPException(
                409, "Ingresso com entrada registrada não pode ser repassado.",
            )
        if ticket.already_transferred:
            raise HTTPException(
                409, "Limite de uma transferência por ingresso atingido.",
            )
        return ticket

    def _recipients(self, account_id: str) -> dict[str, Account]:
        """Associe as contas elegíveis para receber o ingresso."""
        eligible = self.tickets.list_transfer_recipients(
            account_id, require_document=not self.access.is_demo,
        )
        return {account.id: account for account in eligible}

    def _accounts(self) -> dict[str, Account]:
        """Associe as contas aos identificadores usados no histórico."""
        return {account.id: account for account in self.accounts.list_buyers()}

    def _events(self) -> dict[str, Event]:
        """Associe os eventos para contextualizar o repasse."""
        return {
            entry.event.id: entry.event for entry in self.sales.list_events()
        }

    def _draft_for(self, request: Request) -> TransferRequest:
        """Recupere apenas a solicitação vinculada à conta da sessão."""
        account_id = self.access.require_buyer(request)
        draft = self.drafts.find_transfer_draft(
            account_id, request.path_params["transfer_id"],
        )
        if draft is None:
            raise HTTPException(
                404, "Transferência indisponível para esta conta.",
            )
        return draft

    def _summary_redirect(
        self, request: Request, transfer_id: str,
    ) -> Response:
        """Abra o resumo em uma página consultável após o envio."""
        return RedirectResponse(
            request.url_for("transfer_summary", transfer_id=transfer_id),
            status_code=303,
        )
