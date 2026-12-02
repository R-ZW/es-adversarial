"""Apresentação do ingresso e validação pela portaria web."""

from base64 import b64encode
from datetime import datetime

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from ...application.accounts import AccountService
from ...application.admissions import AdmissionService
from ...application.sales import SalesService
from ...domain.access import AccessRole
from ...domain.admissions import Admission, PresentationStatus
from ..qr_images import render_qr
from .access import AccessPages
from .forms import form_text


class AdmissionPages:
    """Conecte a carteira e a portaria aos casos de uso de entrada."""

    def __init__(
        self, access: AccessPages, admissions: AdmissionService,
        accounts: AccountService, sales: SalesService,
    ) -> None:
        """Receba o controle de acesso e os serviços da bilheteria."""
        self.access = access
        self.admissions = admissions
        self.accounts = accounts
        self.sales = sales

    def ticket_page(self, request: Request) -> Response:
        """Exiba a apresentação apenas para a conta titular atual."""
        account_id = self.access.require_buyer(request)
        ticket_id = request.path_params["ticket_id"]
        try:
            self.admissions.get_ticket_presentation(ticket_id, account_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        return self.access.page(request, "admissions/ticket.html")

    def ticket_status(self, request: Request) -> Response:
        """Entregue o estado atual do QR sem permitir armazenamento."""
        headers = {"Cache-Control": "no-store"}
        try:
            account_id = self.access.require_buyer(request)
        except HTTPException as error:
            return JSONResponse(
                {"message": "QR indisponível para esta sessão."},
                status_code=error.status_code, headers=headers,
            )
        ticket_id = request.path_params["ticket_id"]
        try:
            presentation = self.admissions.get_ticket_presentation(
                ticket_id, account_id,
            )
        except ValueError as error:
            return JSONResponse({"message": str(error)}, 404, headers=headers)

        data: dict[str, str | int | None] = {
            "status": presentation.status,
            "message": "A janela de entrada deste evento foi encerrada.",
        }
        if presentation.status is PresentationStatus.BEFORE_WINDOW:
            opens_at = presentation.opens_at.astimezone()
            data["message"] = (
                f"QR disponível em {opens_at:%d/%m/%Y às %H:%M}."
            )
        elif presentation.admitted_at is not None:
            admitted_at = presentation.admitted_at.astimezone()
            data["message"] = (
                f"Entrada registrada em {admitted_at:%d/%m/%Y às %H:%M:%S}."
            )
        elif presentation.code and presentation.expires_at:
            expires_at = presentation.expires_at
            local_expiry = expires_at.astimezone()
            data["message"] = f"QR vigente até {local_expiry:%H:%M:%S}."
            data["image"] = b64encode(render_qr(presentation.code)).decode()
            if self.access.is_demo:
                data["code"] = presentation.code
            else:
                remaining = expires_at - self.admissions.clock()
                data["valid_for_ms"] = int(remaining.total_seconds() * 1000)
        return JSONResponse(data, headers=headers)

    def gate(self, request: Request) -> Response:
        """Disponibilize o leitor para a administração autenticada."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self._gate_page(request)

    async def validate(self, request: Request) -> Response:
        """Valide o código apresentado e mostre o resultado da entrada."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        presenter = form_text(form, "presenter")
        code = form_text(form, "code").strip()
        if not presenter or not code or len(code) > 160:
            message = "Selecione o titular e apresente um código QR válido."
            return await run_in_threadpool(
                self._gate_page, request, presenter=presenter,
                error=message, status_code=422,
            )
        try:
            admission = await run_in_threadpool(
                self.admissions.admit_ticket, code, presenter,
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._gate_page, request, presenter=presenter,
                error=str(error), status_code=409,
            )
        return await run_in_threadpool(
            self._gate_page, request, presenter=presenter,
            admission=admission,
        )

    def _gate_page(
        self, request: Request, *, presenter: str = "",
        error: str | None = None, admission: Admission | None = None,
        status_code: int = 200,
    ) -> Response:
        """Renderize o leitor, o resultado e os controles de demonstração."""
        demo_time: datetime | None = None
        events = []
        if self.access.is_demo:
            demo_time = self.admissions.clock()
            events = [entry.event for entry in self.sales.list_events()]
        return self.access.page(
            request, "admissions/gate.html",
            {
                "buyers": self.accounts.list_buyers(),
                "presenter": presenter,
                "error": error,
                "admission": admission,
                "demo_time": demo_time,
                "events": events,
                "reference_event": request.query_params.get("evento"),
            },
            status_code=status_code,
        )
