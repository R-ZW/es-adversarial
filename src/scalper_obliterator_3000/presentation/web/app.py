"""Servidor do catálogo web com renderização de páginas HTML."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from enum import StrEnum
from pathlib import Path

from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles
from starlette.templating import Jinja2Templates

from ...application.sales import SalesService
from ...infrastructure.sqlite_repository import SQLiteTicketingRepository
from ..formatting import format_reais


class WebMode(StrEnum):
    """Modos que determinam o banco e as rotas da interface web."""

    REAL = "real"
    DEMO = "demo"


def create_app(mode: WebMode, data_directory: Path) -> Starlette:
    """Monte as rotas e os serviços para um modo da bilheteria."""
    is_demo = mode is WebMode.DEMO
    database_name = (
        "ticketing-demo.sqlite3" if is_demo else "ticketing.sqlite3"
    )
    repository = SQLiteTicketingRepository(data_directory / database_name)
    sales_service = SalesService(repository)
    web_directory = Path(__file__).resolve().parent
    templates = Jinja2Templates(directory=web_directory / "templates")
    templates.env.filters["reais"] = format_reais

    @asynccontextmanager
    async def lifespan(_: Starlette) -> AsyncIterator[None]:
        """Inicialize o banco escolhido antes de receber requisições."""
        repository.initialize()
        yield

    def catalog(request: Request, *, error: str | None = None) -> Response:
        """Exiba os eventos da bilheteria e o resultado da carga."""
        return templates.TemplateResponse(
            request=request,
            name="catalog.html",
            context={
                "entries": sales_service.list_events(),
                "is_demo": is_demo,
                "load_result": request.query_params.get("examples"),
                "load_error": error,
            },
            status_code=409 if error else 200,
        )

    def load_examples(request: Request) -> Response:
        """Carregue os exemplos no banco de demonstração."""
        try:
            created = repository.load_demo_data()
        except ValueError as error:
            return catalog(request, error=str(error))
        result = "loaded" if created else "existing"
        location = request.url_for("catalog").include_query_params(
            examples=result,
        )
        return RedirectResponse(location, status_code=303)

    routes: list[Route | Mount] = [
        Route("/", catalog, name="catalog"),
        Mount(
            "/static",
            app=StaticFiles(directory=web_directory / "static"),
            name="static",
        ),
    ]
    if is_demo:
        routes.append(
            Route(
                "/demo/exemplos",
                load_examples,
                methods=["POST"],
                name="load_examples",
            ),
        )
    return Starlette(routes=routes, lifespan=lifespan)
