"""Fila administrativa e decisões das revisões por rede na web."""

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from ...application.accounts import AccountService
from ...application.checkout import CheckoutService
from ...application.sales import SalesService
from ...domain.access import AccessRole
from ...domain.models import ReviewDecision
from ..formatting import format_shared_network
from .access import AccessPages
from .forms import form_text


class ReviewPages:
    """Exiba o sinal de rede e permita decidir cada revisão."""

    def __init__(
        self, access: AccessPages, sales: SalesService,
        accounts: AccountService, checkout: CheckoutService,
    ) -> None:
        """Receba os serviços usados na fila e no detalhe."""
        self.access = access
        self.sales = sales
        self.accounts = accounts
        self.checkout = checkout

    def queue(self, request: Request) -> Response:
        """Liste as revisões para a administração autenticada."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self.access.page(
            request, "reviews/queue.html",
            {
                "orders": self.checkout.list_review_orders(),
                "sales": self._sale_names(),
                "buyers": self._buyer_names(),
            },
        )

    def detail(self, request: Request) -> Response:
        """Mostre o pedido sinalizado, a tentativa relacionada e a decisão."""
        self.access.require_role(request, AccessRole.ADMIN)
        return self._detail_page(request)

    async def decide(self, request: Request) -> Response:
        """Aplique a decisão administrativa ao pedido em revisão."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        order_id = request.path_params["order_id"]
        note = form_text(form, "note")
        decision = form_text(form, "decision")
        if decision not in (ReviewDecision.APPROVE, ReviewDecision.REJECT):
            raise HTTPException(422, "Informe se deseja aprovar ou recusar.")
        try:
            await run_in_threadpool(
                self.checkout.decide_review, order_id,
                ReviewDecision(decision), note,
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._detail_page, request, note=note, error=str(error),
            )
        return RedirectResponse(
            request.url_for("review_detail", order_id=order_id),
            status_code=303,
        )

    def _detail_page(
        self, request: Request, *, note: str = "", error: str | None = None,
    ) -> Response:
        """Prepare os dados administrativos da revisão solicitada."""
        order_id = request.path_params["order_id"]
        order = next(
            (item for item in self.checkout.list_review_orders()
             if item.request.id == order_id),
            None,
        )
        if order is None:
            raise HTTPException(404, "Revisão não encontrada.")
        details = self.checkout.get_review_details(order_id)
        network_title, network_value = format_shared_network(
            order.request.network_label,
        )
        return self.access.page(
            request, "reviews/detail.html",
            {
                "order": order,
                "details": details,
                "event_name": self._sale_names()[order.request.sale_id],
                "buyers": self._buyer_names(),
                "network_title": network_title,
                "network_value": network_value,
                "note": note,
                "error": error,
            },
            status_code=422 if error else 200,
        )

    def _sale_names(self) -> dict[str, str]:
        """Associe cada venda ao nome do evento."""
        return {
            entry.sale.id: entry.event.name
            for entry in self.sales.list_events() if entry.sale is not None
        }

    def _buyer_names(self) -> dict[str, str]:
        """Associe a conta ao nome de comprador mostrado na revisão."""
        return {
            buyer.id: f"{buyer.display_name} (@{buyer.username})"
            for buyer in self.accounts.list_buyers()
        }
