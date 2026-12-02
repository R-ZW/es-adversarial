"""Conferência administrativa do titular em pedidos da interface web."""

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from ...application.accounts import AccountService
from ...application.checkout import CheckoutService
from ...application.sales import SalesService
from ...domain.access import AccessRole
from ...domain.models import AdministrativeVerification
from .access import AccessPages
from .forms import form_text


class VerificationPages:
    """Exiba e conclua conferências documentais no modo real."""

    def __init__(
        self, access: AccessPages, accounts: AccountService,
        checkout: CheckoutService, sales: SalesService,
    ) -> None:
        """Receba os serviços de autorização, pedidos e catálogo."""
        self.access = access
        self.accounts = accounts
        self.checkout = checkout
        self.sales = sales

    def show(self, request: Request) -> Response:
        """Liste as reservas e, quando selecionada, detalhe uma conferência."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self._render(request)

    async def decide(self, request: Request) -> Response:
        """Aplique a decisão feita por um administrador autenticado."""
        actor = await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        if actor.account_id is None:
            raise HTTPException(403, "Use uma conta de administrador.")
        form = await self.access.verified_form(request)
        action = form_text(form, "action")
        if action not in ("verify", "reject"):
            raise HTTPException(422, "Selecione o resultado da conferência.")
        if action == "verify" and form_text(form, "checked") != "yes":
            return await run_in_threadpool(
                self._render, request,
                error="Confirme que conferiu o documento com o titular.",
            )
        order_id = request.path_params["order_id"]
        records = await run_in_threadpool(
            self.checkout.list_administrative_verifications,
        )
        record = _find_verification(records, order_id)
        try:
            await run_in_threadpool(
                self.checkout.complete_administrative_verification,
                record.order.request.account_id, order_id, actor.account_id,
                form_text(form, "cpf") if action == "verify" else None,
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._render, request, error=str(error),
            )
        return RedirectResponse(
            request.url_for("verification_detail", order_id=order_id),
            status_code=303,
        )

    def _render(
        self, request: Request, *, error: str | None = None,
    ) -> Response:
        """Mostre os pedidos e a decisão sem incluir documentos pessoais."""
        records = self.checkout.list_administrative_verifications()
        order_id = request.path_params.get("order_id")
        return self.access.page(
            request, "verification/administration.html",
            {
                "records": records,
                "selected": _find_verification(records, order_id)
                if order_id else None,
                "buyers": {
                    account.id: account
                    for account in self.accounts.list_buyers()
                },
                "sale_names": {
                    entry.sale.id: entry.event.name
                    for entry in self.sales.list_events()
                    if entry.sale is not None
                },
                "error": error,
            },
            status_code=422 if error else 200,
        )


def _find_verification(
    records: list[AdministrativeVerification], order_id: str,
) -> AdministrativeVerification:
    """Localize um pedido destinado à conferência administrativa."""
    record = next(
        (item for item in records if item.order.request.id == order_id), None,
    )
    if record is None:
        raise HTTPException(404, "Conferência de titularidade indisponível.")
    return record
