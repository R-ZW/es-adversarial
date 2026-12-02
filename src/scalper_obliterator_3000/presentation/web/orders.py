"""Compra simulada, histórico e carteira da bilheteria web."""

from dataclasses import replace
from uuid import uuid4

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from ...application.checkout import CheckoutService
from ...application.sales import SalesService
from ...application.tickets import TicketService
from ...domain.access import AccessRole
from ...domain.models import (
    Event,
    OrderRequest,
    SaleSession,
    VerificationMethod,
)
from ...domain.networks import fictional_network_label, ip_network_label
from ...infrastructure.web_access import SQLiteWebRepository
from .access import AccessPages
from .forms import form_text, positive_integer

class OrderPages:
    """Use a conta da sessão nas consultas e na confirmação do pedido."""

    def __init__(
        self,
        access: AccessPages,
        sales: SalesService,
        checkout: CheckoutService,
        tickets: TicketService,
        drafts: SQLiteWebRepository,
    ) -> None:
        """Receba os casos de uso e o repositório de rascunhos."""
        self.access = access
        self.sales = sales
        self.checkout = checkout
        self.tickets = tickets
        self.drafts = drafts

    def begin(self, request: Request) -> Response:
        """Mostre as vendas e a quantidade para iniciar o pedido."""
        account_id = self._buyer_id(request)
        return self._begin_page(
            request, sale_id=request.query_params.get("venda", ""),
            network_label=f"rede-{account_id[:8]}" if self.access.is_demo
            else "",
        )

    async def prepare(self, request: Request) -> Response:
        """Valide os campos e guarde o pedido a ser revisado."""
        account_id = await run_in_threadpool(self._buyer_id, request)
        form = await self.access.verified_form(request)
        sale_id = form_text(form, "sale_id")
        quantity = form_text(form, "quantity")
        network_label = (
            form_text(form, "network_label") if self.access.is_demo else ""
        )
        sales = await run_in_threadpool(self._open_sales)
        selection = sales.get(sale_id)
        try:
            if selection is None:
                raise ValueError("Selecione um evento com venda aberta.")
            draft = OrderRequest(
                uuid4().hex, account_id, sale_id,
                positive_integer(quantity, "A quantidade"),
                fictional_network_label(network_label) if self.access.is_demo
                else None,
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._begin_page, request, sale_id=sale_id,
                quantity=quantity, network_label=network_label,
                error=str(error),
            )
        await run_in_threadpool(self.drafts.add_order_draft, draft)
        return RedirectResponse(
            request.url_for("review_order", order_id=draft.id),
            status_code=303,
        )

    def review(self, request: Request) -> Response:
        """Mostre o resumo e retome o resultado se já houve confirmação."""
        draft = self._get_draft(request)
        if self._has_result(draft):
            return self._receipt_redirect(request, draft.id)

        event, sale = self._checkout_sale(draft.sale_id)
        return self.access.page(
            request, "orders/review.html",
            {"event": event, "sale": sale, "draft": draft},
        )

    async def confirm(self, request: Request) -> Response:
        """Processe a compra com o identificador que veio do resumo."""
        draft = await run_in_threadpool(self._get_draft, request)
        await self.access.verified_form(request)
        if not await run_in_threadpool(self._has_result, draft):
            await run_in_threadpool(self._checkout_sale, draft.sale_id)
            order_request = replace(
                draft, network_label=self._network_label(request, draft),
                verification_method=(
                    VerificationMethod.SYNTHETIC if self.access.is_demo
                    else VerificationMethod.ADMINISTRATIVE
                ),
            )
            try:
                await run_in_threadpool(
                    self.checkout.place_order, order_request,
                )
            except ValueError as error:
                # Outra confirmação pode ter registrado este rascunho.
                if not await run_in_threadpool(self._has_result, draft):
                    raise HTTPException(409, str(error)) from error
        return self._receipt_redirect(request, draft.id)

    def history(self, request: Request) -> Response:
        """Liste as tentativas de compra da conta autenticada."""
        account_id = self._buyer_id(request)
        return self.access.page(
            request, "orders/history.html",
            {
                "orders": self.checkout.list_orders(account_id),
                "events_by_sale": {
                    sale_id: event for sale_id, (event, _) in
                    self._open_sales().items()
                },
            },
        )

    def receipt(self, request: Request) -> Response:
        """Abra o resultado do pedido e os ingressos emitidos para ele."""
        return self._receipt_page(request)

    async def appeal(self, request: Request) -> Response:
        """Registre a contestação do comprador do pedido."""
        account_id = await run_in_threadpool(self._buyer_id, request)
        form = await self.access.verified_form(request)
        order_id = request.path_params["order_id"]
        try:
            await run_in_threadpool(
                self.checkout.submit_appeal, account_id, order_id,
                form_text(form, "appeal"),
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._receipt_page, request, error=str(error),
            )
        return self._receipt_redirect(request, order_id)

    async def verify_holder(self, request: Request) -> Response:
        """Conclua a verificação fictícia do pedido da conta atual."""
        account_id = await run_in_threadpool(self._buyer_id, request)
        form = await self.access.verified_form(request)
        order_id = request.path_params["order_id"]
        action = form_text(form, "action")
        if action not in ("verify", "fail"):
            raise HTTPException(422, "Selecione o resultado da verificação.")
        code = form_text(form, "holder_code") if action == "verify" else None
        try:
            await run_in_threadpool(
                self.checkout.complete_verification, account_id, order_id,
                code,
            )
        except ValueError as error:
            return await run_in_threadpool(
                self._receipt_page, request, error=str(error),
            )
        return self._receipt_redirect(request, order_id)

    def _receipt_page(
        self, request: Request, *, error: str | None = None,
    ) -> Response:
        """Monte o resultado do pedido e a contestação da conta."""
        account_id = self._buyer_id(request)
        order_id = request.path_params["order_id"]
        try:
            order = self.checkout.get_order(account_id, order_id)
        except ValueError as error:
            raise HTTPException(404, str(error)) from error
        event, _ = self._open_sales()[order.request.sale_id]
        tickets = self.tickets.list_order_tickets(account_id, order_id)
        return self.access.page(
            request, "orders/receipt.html",
            {
                "order": order,
                "event": event,
                "tickets": tickets,
                "appeal": self.checkout.get_appeal(account_id, order_id),
                "verification_now": self.checkout.clock(),
                "error": error,
            },
            status_code=422 if error else 200,
        )

    def wallet(self, request: Request) -> Response:
        """Exiba apenas os ingressos da conta titular na sessão."""
        account_id = self._buyer_id(request)
        events = {
            entry.event.id: entry.event for entry in self.sales.list_events()
        }
        tickets = self.tickets.list_tickets(account_id)
        return self.access.page(
            request, "orders/wallet.html",
            {"tickets": tickets, "events": events},
        )

    def _begin_page(
        self, request: Request, *, sale_id: str, quantity: str = "1",
        network_label: str = "", error: str | None = None,
    ) -> Response:
        """Abra a seleção de vendas com os valores do formulário."""
        sales = self._open_sales()
        available = [
            (event, sale) for event, sale in sales.values()
            if sale.available_quantity > 0
        ]
        return self.access.page(
            request, "orders/checkout.html",
            {
                "available": available,
                "sale_id": sale_id,
                "quantity": quantity,
                "network_label": network_label,
                "error": error,
            },
            status_code=422 if error else 200,
        )

    def _open_sales(self) -> dict[str, tuple[Event, SaleSession]]:
        """Associe as vendas abertas aos eventos correspondentes."""
        return {
            entry.sale.id: (entry.event, entry.sale)
            for entry in self.sales.list_events() if entry.sale is not None
        }

    def _checkout_sale(self, sale_id: str) -> tuple[Event, SaleSession]:
        """Localize a venda aberta correspondente ao pedido."""
        selection = self._open_sales().get(sale_id)
        if selection is None:
            raise HTTPException(404, "Venda indisponível.")
        return selection

    def _buyer_id(self, request: Request) -> str:
        """Resolva a conta compradora pela sessão, sem ler o formulário."""
        identity = self.access.require_role(request, AccessRole.BUYER)
        if identity.account_id is None:
            raise HTTPException(403, "Escolha uma conta de comprador.")
        return identity.account_id

    def _get_draft(self, request: Request) -> OrderRequest:
        """Recupere o rascunho que pertence à conta da sessão."""
        account_id = self._buyer_id(request)
        draft = self.drafts.find_order_draft(
            account_id, request.path_params["order_id"],
        )
        if draft is None:
            raise HTTPException(404, "Pedido indisponível para esta conta.")
        return draft

    def _network_label(self, request: Request, draft: OrderRequest) -> str:
        """Use a rede fictícia do resumo ou o IP observado na confirmação."""
        if self.access.is_demo:
            return draft.network_label or f"rede-{draft.account_id[:8]}"
        host = request.client.host if request.client is not None else ""
        try:
            return ip_network_label(host)
        except ValueError as error:
            raise HTTPException(
                400, "Não foi possível identificar o IP da conexão.",
            ) from error

    def _has_result(self, draft: OrderRequest) -> bool:
        """Indique se o checkout já gravou o resultado deste rascunho."""
        try:
            self.checkout.get_order(draft.account_id, draft.id)
        except ValueError:
            return False
        return True

    def _receipt_redirect(self, request: Request, order_id: str) -> Response:
        """Encaminhe a confirmação para uma página consultável por GET."""
        return RedirectResponse(
            request.url_for("receipt", order_id=order_id), status_code=303,
        )
