"""Páginas de acesso, proteção de formulários e controle de papéis."""

from collections.abc import Callable, Mapping
from secrets import compare_digest

from starlette.concurrency import run_in_threadpool
from starlette.datastructures import FormData
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response
from starlette.templating import Jinja2Templates

from ...application.access import (
    MAX_PASSWORD_LENGTH,
    MIN_PASSWORD_LENGTH,
    SESSION_SECONDS,
    AccessService,
    SessionExpired,
)
from ...application.accounts import AccountService
from ...domain.access import AccessRole, WebIdentity
from .forms import form_text


class AccessPages:
    """Integre as sessões do servidor às páginas da bilheteria."""

    def __init__(
        self,
        service: AccessService,
        accounts: AccountService,
        templates: Jinja2Templates,
        is_demo: bool,
    ) -> None:
        """Configure o contexto comum ao modo escolhido."""
        self.service = service
        self.accounts = accounts
        self.templates = templates
        self.is_demo = is_demo
        self.cookie_name = "ticketing-demo-session" if is_demo else (
            "ticketing-session"
        )

    def page(
        self,
        request: Request,
        template: str,
        context: Mapping[str, object] | None = None,
        *,
        needs_form: bool = False,
        status_code: int = 200,
    ) -> Response:
        """Renderize a página e crie sessão de visitante para formulários."""
        session = self.service.load_session(self._cookie(request))
        new_token = None
        if needs_form and session is None:
            new_token, session = self.service.start_session(None)
        response = self.templates.TemplateResponse(
            request=request,
            name=template,
            context={
                "is_demo": self.is_demo,
                "identity": session.identity if session else None,
                "csrf_token": session.csrf_token if session else "",
                **(context or {}),
            },
            status_code=status_code,
            headers={"Cache-Control": "no-store"},
        )
        if new_token:
            self._set_cookie(request, response, new_token)
        return response

    async def verified_form(self, request: Request) -> FormData:
        """Confira o token do formulário na sessão atual."""
        session = await run_in_threadpool(
            self.service.load_session, self._cookie(request),
        )
        if session is None:
            raise HTTPException(403, "Abra a página para iniciar uma sessão.")
        mime_type = request.headers.get("content-type", "").split(";")[0]
        if mime_type != "application/x-www-form-urlencoded":
            raise HTTPException(415, "Formato de formulário inválido.")
        form = await request.form()
        submitted_token = form_text(form, "csrf_token")
        if not compare_digest(
            submitted_token.encode(), session.csrf_token.encode(),
        ):
            raise HTTPException(
                403, "Formulário inválido. Abra a página novamente."
            )
        return form

    def require_role(self, request: Request, role: AccessRole) -> WebIdentity:
        """Obtenha a identidade com o papel exigido pela operação."""
        session = self.service.load_session(self._cookie(request))
        if session is None or session.identity is None:
            raise HTTPException(401)
        if session.identity.role is not role:
            raise HTTPException(403, "Seu perfil não tem acesso a esta área.")
        return session.identity

    def require_buyer(self, request: Request) -> str:
        """Obtenha o identificador do comprador a partir da sessão."""
        identity = self.require_role(request, AccessRole.BUYER)
        if identity.account_id is None:
            raise HTTPException(403, "Escolha uma conta de comprador.")
        return identity.account_id

    def protected_page(
        self, title: str, role: AccessRole,
    ) -> Callable[[Request], Response]:
        """Associe uma área em migração a seu papel autorizado."""
        def show(request: Request) -> Response:
            """Exiba a área apenas para a identidade autenticada."""
            self.require_role(request, role)
            return self.page(request, "access/area.html", {"title": title})

        return show

    async def sign_in(self, request: Request) -> Response:
        """Exiba o login ou confira as credenciais enviadas."""
        if request.method != "POST":
            registered = request.query_params.get("cadastro") == "ok"
            context = {"registered": registered}
            return await run_in_threadpool(
                self.page, request, "access/login.html", context,
                needs_form=True,
            )
        form = await self.verified_form(request)
        username = form_text(form, "username")
        identity = await run_in_threadpool(
            self.service.authenticate, username, form_text(form, "password"),
        )
        if identity is None:
            return await run_in_threadpool(
                self.page, request, "access/login.html",
                {"error": "Usuário ou senha inválidos.", "username": username},
                status_code=401,
            )
        return await run_in_threadpool(self._signed_in, request, identity)

    async def register(self, request: Request) -> Response:
        """Exiba o cadastro ou registre a conta com credenciais."""
        context = {
            "minimum": MIN_PASSWORD_LENGTH, "maximum": MAX_PASSWORD_LENGTH,
        }
        if request.method != "POST":
            return await run_in_threadpool(
                self.page, request, "access/register.html", context,
                needs_form=True,
            )
        form = await self.verified_form(request)
        username = form_text(form, "username")
        display_name = form_text(form, "display_name")
        try:
            await run_in_threadpool(
                self.service.register_buyer, display_name, username,
                form_text(form, "password"),
            )
        except ValueError as error:
            context.update(
                error=str(error), username=username, display_name=display_name,
            )
            return await run_in_threadpool(
                self.page, request, "access/register.html", context,
                status_code=422,
            )
        location = request.url_for("sign_in").include_query_params(
            cadastro="ok",
        )
        return RedirectResponse(location, status_code=303)

    async def demo_access(self, request: Request) -> Response:
        """Selecione o papel de administração ou um comprador fictício."""
        buyers = await run_in_threadpool(self.accounts.list_buyers)
        if request.method != "POST":
            return await run_in_threadpool(
                self.page, request, "access/demo.html", {"buyers": buyers},
                needs_form=True,
            )
        form = await self.verified_form(request)
        profile = form_text(form, "profile")
        if profile == "admin":
            identity = WebIdentity(AccessRole.ADMIN, None, "Administração")
        else:
            buyer = next(
                (account for account in buyers if account.id == profile), None,
            )
            if buyer is None:
                raise HTTPException(422, "Selecione uma conta disponível.")
            identity = WebIdentity(
                AccessRole.BUYER, buyer.id, buyer.display_name,
            )
        return await run_in_threadpool(self._signed_in, request, identity)

    async def sign_out(self, request: Request) -> Response:
        """Encerre a sessão e limpe o identificador no navegador."""
        await self.verified_form(request)
        token = self._cookie(request)
        if token is not None:
            await run_in_threadpool(self.service.close_session, token)
        response = RedirectResponse(
            request.url_for("catalog"), status_code=303,
        )
        response.delete_cookie(self.cookie_name)
        return response

    def http_error(self, request: Request, error: HTTPException) -> Response:
        """Redirecione visitantes ou mostre uma mensagem de acesso."""
        if error.status_code == 401:
            route = "demo_access" if self.is_demo else "sign_in"
            return RedirectResponse(request.url_for(route), status_code=303)
        detail = error.detail
        if error.status_code == 404:
            detail = "Página indisponível."
        response = self.page(
            request, "access/error.html", {"message": detail},
            status_code=error.status_code,
        )
        response.headers.update(error.headers or {})
        return response

    def expired_error(
        self, request: Request, error: SessionExpired,
    ) -> Response:
        """Informe quando uma ação já encerrou ou trocou a sessão."""
        return self.page(
            request, "access/error.html", {"message": str(error)},
            status_code=403,
        )

    def _signed_in(self, request: Request, identity: WebIdentity) -> Response:
        """Troque a sessão e redirecione ao catálogo autenticado."""
        token, _ = self.service.start_session(self._cookie(request), identity)
        response = RedirectResponse(
            request.url_for("catalog"), status_code=303,
        )
        self._set_cookie(request, response, token)
        return response

    def _cookie(self, request: Request) -> str | None:
        """Leia o identificador do modo em execução."""
        return request.cookies.get(self.cookie_name)

    def _set_cookie(
        self, request: Request, response: Response, token: str,
    ) -> None:
        """Envie apenas o identificador opaco com proteção do navegador."""
        response.set_cookie(
            self.cookie_name,
            token,
            max_age=SESSION_SECONDS,
            httponly=True,
            samesite="lax",
            secure=request.url.scheme == "https",
        )
