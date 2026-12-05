"""Servidor da bilheteria web com renderização de páginas HTML."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from enum import StrEnum
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.middleware.base import (
    BaseHTTPMiddleware,
    RequestResponseEndpoint,
)
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from ...application.access import AccessService, SessionExpired
from ...application.accounts import AccountService
from ...application.admissions import AdmissionService
from ...application.checkout import CheckoutService
from ...application.sales import SalesService
from ...application.tickets import TicketService
from ...domain.access import AccessRole
from ...domain.admissions import QR_ROTATION_SECONDS, admission_window
from ...infrastructure.web_access import SQLiteWebRepository
from ..formatting import format_order_status, format_reais
from .access import AccessPages
from .admissions import AdmissionPages
from .events import EventPages
from .forms import form_text
from .orders import OrderPages
from .reviews import ReviewPages
from .transfers import TransferPages
from .verifications import VerificationPages


class WebMode(StrEnum):
    """Modos que determinam o banco e as rotas da interface web."""

    REAL = "real"
    DEMO = "demo"


def database_path(mode: WebMode, data_directory: Path) -> Path:
    """Resolva o banco correspondente ao modo de execução."""
    database_name = (
        "ticketing-demo.sqlite3" if mode is WebMode.DEMO
        else "ticketing.sqlite3"
    )
    return data_directory / database_name


SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "same-origin",
}


async def add_security_headers(
    request: Request, call_next: RequestResponseEndpoint,
) -> Response:
    """Acrescente os cabeçalhos de segurança a todas as respostas."""
    response = await call_next(request)
    for name, value in SECURITY_HEADERS.items():
        response.headers.setdefault(name, value)
    return response


def create_app(
    mode: WebMode, data_directory: Path, *,
    allowed_hosts: tuple[str, ...] = (),
    runs_directory: Path | None = None,
) -> Starlette:
    """Monte as rotas e os serviços para um modo da bilheteria."""
    is_demo = mode is WebMode.DEMO
    repository = SQLiteWebRepository(database_path(mode, data_directory))
    if is_demo:
        repository.clock = repository.demo_now
    sales_service = SalesService(repository)
    web_directory = Path(__file__).resolve().parent
    templates = Jinja2Templates(directory=web_directory / "templates")
    templates.env.filters["reais"] = format_reais
    templates.env.filters["order_status"] = format_order_status
    accounts = AccountService(repository)
    checkout = CheckoutService(repository, repository.clock)
    tickets = TicketService(repository, repository.clock)
    access = AccessPages(
        AccessService(repository), accounts, templates, is_demo,
    )
    event_pages = EventPages(
        access, sales_service, repository.clock if is_demo else None,
    )
    order_pages = OrderPages(
        access, sales_service, checkout,
        tickets, repository,
    )
    review_pages = ReviewPages(access, sales_service, accounts, checkout)
    verification_pages = VerificationPages(
        access, accounts, checkout, sales_service,
    )
    transfer_pages = TransferPages(
        access, accounts, sales_service, tickets, repository,
    )
    admission_pages = AdmissionPages(
        access, AdmissionService(repository, repository.clock),
        accounts, sales_service,
    )

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        """Inicialize o banco escolhido antes de receber requisições."""
        repository.initialize()
        if is_demo:
            repository.initialize_demo_clock()
        yield

    def catalog(request: Request, *, error: str | None = None) -> Response:
        """Exiba os eventos da bilheteria e o resultado da carga."""
        return access.page(
            request,
            "catalog.html",
            {
                "entries": sales_service.list_events(),
                "load_result": request.query_params.get("examples"),
                "load_error": error,
            },
            needs_form=is_demo,
            status_code=409 if error else 200,
        )

    async def load_examples(request: Request) -> Response:
        """Carregue os exemplos no banco de demonstração."""
        await access.verified_form(request)
        try:
            created = await run_in_threadpool(repository.load_demo_data)
        except ValueError as error:
            return await run_in_threadpool(catalog, request, error=str(error))
        result = "loaded" if created else "existing"
        location = request.url_for("catalog").include_query_params(
            examples=result,
        )
        return RedirectResponse(location, status_code=303)

    async def advance_demo_clock(request: Request) -> Response:
        """Avance o relógio de demonstração por um intervalo previsto."""
        await run_in_threadpool(
            access.require_role, request, AccessRole.ADMIN,
        )
        form = await access.verified_form(request)
        seconds = form_text(form, "seconds")
        if seconds not in ("30", "60"):
            raise HTTPException(422, "Escolha um intervalo do relógio.")
        await run_in_threadpool(repository.advance_demo_clock, int(seconds))
        return RedirectResponse(
            request.url_for("administration"), status_code=303,
        )

    async def set_admission_clock(request: Request) -> Response:
        """Avance o relógio até um limite da janela ou por uma rotação."""
        await run_in_threadpool(
            access.require_role, request, AccessRole.ADMIN,
        )
        form = await access.verified_form(request)
        event_id = form_text(form, "event_id")
        entries = await run_in_threadpool(sales_service.list_events)
        event = next(
            (entry.event for entry in entries if entry.event.id == event_id),
            None,
        )
        if event is None:
            raise HTTPException(422, "Selecione um evento de referência.")
        action = form_text(form, "action")
        opens_at, closes_at = admission_window(event.starts_at)
        if action == "rotate":
            await run_in_threadpool(
                repository.advance_demo_clock, QR_ROTATION_SECONDS,
            )
        elif action in ("open", "close"):
            await run_in_threadpool(
                repository.advance_demo_clock,
                earliest=opens_at if action == "open" else closes_at,
            )
        else:
            raise HTTPException(422, "Escolha um controle do relógio.")
        location = request.url_for("admission").include_query_params(
            evento=event_id,
        )
        return RedirectResponse(location, status_code=303)

    routes: list[Route | Mount] = [
        Route("/", catalog, name="catalog"),
        Route("/sair", access.sign_out, methods=["POST"], name="sign_out"),
        Route("/comprar", order_pages.begin, name="checkout"),
        Route("/comprar", order_pages.prepare, methods=["POST"]),
        Route(
            "/pedido/{order_id}/revisar", order_pages.review,
            name="review_order",
        ),
        Route(
            "/pedido/{order_id}/revisar", order_pages.confirm,
            methods=["POST"],
        ),
        Route("/pedidos", order_pages.history, name="orders"),
        Route("/pedidos/{order_id}", order_pages.receipt, name="receipt"),
        Route(
            "/pedidos/{order_id}/contestacao", order_pages.appeal,
            methods=["POST"], name="appeal",
        ),
        Route("/ingressos", order_pages.wallet, name="wallet"),
        Route(
            "/ingressos/{ticket_id}/apresentar", admission_pages.ticket_page,
            name="present_ticket",
        ),
        Route(
            "/ingressos/{ticket_id}/apresentacao",
            admission_pages.ticket_status, name="ticket_presentation",
        ),
        Route(
            "/ingressos/{ticket_id}/transferir", transfer_pages.select,
            name="select_recipient",
        ),
        Route(
            "/ingressos/{ticket_id}/transferir", transfer_pages.prepare,
            methods=["POST"],
        ),
        Route(
            "/transferencias/{transfer_id}", transfer_pages.summary,
            name="transfer_summary",
        ),
        Route(
            "/transferencias/{transfer_id}", transfer_pages.confirm,
            methods=["POST"],
        ),
        Route("/administracao", event_pages.show, name="administration"),
        Route("/administracao", event_pages.create, methods=["POST"]),
        Route(
            "/administracao/eventos/{event_id}/abrir",
            event_pages.open_sale, methods=["POST"], name="open_sale",
        ),
        Route(
            "/administracao/vendas/{sale_id}/revisao",
            event_pages.set_network_review, methods=["POST"],
            name="set_network_review",
        ),
        Route(
            "/administracao/vendas/{sale_id}/titular",
            event_pages.set_holder_verification, methods=["POST"],
            name="require_holder_verification",
        ),
        Route(
            "/administracao/vendas/{sale_id}/nominais",
            event_pages.set_nominal_tickets, methods=["POST"],
            name="require_nominal_tickets",
        ),
        Route(
            "/administracao/transferencias", transfer_pages.history,
            name="transfer_history",
        ),
        Route(
            "/administracao/revisoes", review_pages.queue, name="reviews",
        ),
        Route(
            "/administracao/revisoes/{order_id}", review_pages.detail,
            name="review_detail",
        ),
        Route(
            "/administracao/revisoes/{order_id}/decisao", review_pages.decide,
            methods=["POST"], name="decide_review",
        ),
        Route("/portaria", admission_pages.gate, name="admission"),
        Route("/portaria", admission_pages.validate, methods=["POST"]),
        Mount(
            "/static",
            app=StaticFiles(directory=web_directory / "static"),
            name="static",
        ),
    ]
    if is_demo:
        from .simulation import SimulationPages

        simulation = SimulationPages(
            access, database_path(mode, data_directory),
            runs_directory or data_directory / "experiments",
        )
        routes.extend([
            Route("/simulacao", simulation.show, name="simulation"),
            Route(
                "/simulacao", simulation.create, methods=["POST"],
                name="simulation_create",
            ),
            Route(
                "/simulacao/{run_id}", simulation.details,
                name="simulation_run",
            ),
            Route(
                "/simulacao/{run_id}/avancar", simulation.advance,
                methods=["POST"], name="simulation_advance",
            ),
            Route(
                "/demo/exemplos",
                load_examples,
                methods=["POST"],
                name="load_examples",
            ),
            Route(
                "/demo/acesso", access.demo_access, methods=["GET", "POST"],
                name="demo_access",
            ),
            Route(
                "/demo/relogio", advance_demo_clock, methods=["POST"],
                name="advance_demo_clock",
            ),
            Route(
                "/demo/portaria/relogio", set_admission_clock,
                methods=["POST"], name="admission_clock",
            ),
            Route(
                "/pedidos/{order_id}/verificacao", order_pages.verify_holder,
                methods=["POST"], name="verify_holder",
            ),
        ])
    else:
        routes.extend([
            Route(
                "/entrar", access.sign_in, methods=["GET", "POST"],
                name="sign_in",
            ),
            Route(
                "/cadastro", access.register, methods=["GET", "POST"],
                name="register",
            ),
            Route(
                "/administracao/verificacoes", verification_pages.show,
                name="verifications",
            ),
            Route(
                "/administracao/verificacoes/{order_id}",
                verification_pages.show, name="verification_detail",
            ),
            Route(
                "/administracao/verificacoes/{order_id}/decisao",
                verification_pages.decide, methods=["POST"],
                name="decide_verification",
            ),
        ])
    return Starlette(
        routes=routes,
        lifespan=lifespan,
        exception_handlers={
            HTTPException: access.http_error,
            SessionExpired: access.expired_error,
        },
        middleware=[
            Middleware(BaseHTTPMiddleware, dispatch=add_security_headers),
            Middleware(
                TrustedHostMiddleware,
                allowed_hosts=["127.0.0.1", "localhost", *allowed_hosts],
            ),
        ],
    )
