"""Cadastro de eventos e abertura de vendas na administração web."""

from collections.abc import Callable
from datetime import date, datetime, time

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from ...application.sales import SalesService
from ...domain.access import AccessRole
from ..formatting import parse_price_cents
from .access import AccessPages
from .forms import form_text, positive_integer


class EventPages:
    """Ligue os formulários de gestão aos casos de uso de eventos."""

    def __init__(
        self, access: AccessPages, sales: SalesService,
        demo_clock: Callable[[], datetime] | None = None,
    ) -> None:
        """Compartilhe o controle de acesso e o serviço de vendas."""
        self.access = access
        self.sales = sales
        self.demo_clock = demo_clock

    def show(self, request: Request) -> Response:
        """Exiba o formulário e a lista de eventos à administração."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self._render(request)

    async def create(self, request: Request) -> Response:
        """Cadastre o evento informado e atualize a lista."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        fields = {
            name: form_text(form, name)
            for name in ("name", "date", "time", "price", "capacity", "limit")
        }
        try:
            starts_at = _parse_event_time(fields["date"], fields["time"])
            if len(fields["name"].strip()) > 120:
                raise ValueError("Use um nome com até 120 caracteres.")
            await run_in_threadpool(
                self.sales.create_event,
                name=fields["name"],
                starts_at=starts_at,
                price_cents=parse_price_cents(fields["price"]),
                capacity=positive_integer(fields["capacity"], "A capacidade"),
                account_limit=positive_integer(fields["limit"], "O limite"),
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._render, request, fields=fields, error=str(error),
            )
        location = request.url_for("administration").include_query_params(
            resultado="cadastrado",
        )
        return RedirectResponse(location, status_code=303)

    async def open_sale(self, request: Request) -> Response:
        """Abra uma venda preservando a sessão se ela já foi aberta."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        await self.access.verified_form(request)
        event_id = request.path_params["event_id"]
        try:
            await run_in_threadpool(self.sales.open_manual_sale, event_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        location = request.url_for("administration").include_query_params(
            resultado="aberto",
        )
        return RedirectResponse(location, status_code=303)

    async def set_network_review(self, request: Request) -> Response:
        """Altere a revisão por rede para os próximos pedidos da venda."""
        return await self._set_policy(request, self.sales.set_network_review)

    async def set_holder_verification(self, request: Request) -> Response:
        """Altere a verificação de titular para os próximos pedidos."""
        return await self._set_policy(
            request, self.sales.set_holder_verification,
        )

    async def set_nominal_tickets(self, request: Request) -> Response:
        """Altere a disponibilidade de transferências oficiais na venda."""
        return await self._set_policy(
            request, self.sales.set_nominal_tickets, error_status=409,
        )

    async def _set_policy(
        self, request: Request, configure: Callable[[str, bool], None],
        *, error_status: int = 404,
    ) -> Response:
        """Valide a alteração de uma política da venda."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        enabled = form_text(form, "enabled")
        if enabled not in ("on", "off"):
            raise HTTPException(422, "Selecione o estado da política.")
        sale_id = request.path_params["sale_id"]
        try:
            await run_in_threadpool(
                configure, sale_id, enabled == "on",
            )
        except ValueError as error:
            raise HTTPException(error_status, str(error)) from error
        location = request.url_for("administration").include_query_params(
            resultado="politica",
        )
        return RedirectResponse(location, status_code=303)

    def _render(
        self, request: Request, *,
        fields: dict[str, str] | None = None, error: str | None = None,
    ) -> Response:
        """Renderize a gestão com valores iniciais ou campos já enviados."""
        return self.access.page(
            request, "events/administration.html",
            {
                "entries": self.sales.list_events(),
                "manage_events": True,
                "result": request.query_params.get("resultado"),
                "demo_time": self.demo_clock() if self.demo_clock else None,
                "fields": fields if fields is not None else {
                    "date": date.today().isoformat(), "time": "20:00",
                    "capacity": "100", "limit": "4",
                },
                "error": error,
            },
            status_code=422 if error else 200,
        )


def _parse_event_time(date_text: str, time_text: str) -> datetime:
    """Converta os campos de data e hora para o horário local do evento."""
    try:
        day = date.fromisoformat(date_text)
        hour = time.fromisoformat(time_text)
    except ValueError as error:
        raise ValueError("Informe a data e o horário do evento.") from error
    if hour.tzinfo is not None:
        raise ValueError("Informe o horário local do evento.")
    return datetime.combine(day, hour)
