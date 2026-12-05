"""Testes das validações de contas, eventos, vendas e pedidos."""

from datetime import UTC, datetime
from unittest import TestCase

from scalper_obliterator_3000.domain.models import (
    Account,
    Event,
    Order,
    OrderRequest,
    OrderStatus,
    SaleSession,
)

STARTS_AT = datetime(2026, 12, 6, 22, 0, tzinfo=UTC)


class AccountTest(TestCase):
    """Cadastro local de compradores."""

    def test_accepts_valid_account(self) -> None:
        """Aceite nome de exibição e nome de usuário dentro das regras."""
        account = Account("conta-1", "Ana", "demo-ana")
        self.assertEqual(account.username, "demo-ana")

    def test_rejects_blank_or_long_display_name(self) -> None:
        """Recuse nome vazio, só com espaços ou com mais de 80 caracteres."""
        for name in ("", "   ", "a" * 81):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Account("conta-1", name, "demo-ana")

    def test_rejects_invalid_username(self) -> None:
        """Recuse nomes curtos, longos, com maiúsculas, espaço ou acento."""
        for username in ("an", "a" * 31, "Ana", "ana maria", "joão"):
            with self.subTest(username=username), self.assertRaises(ValueError):
                Account("conta-1", "Ana", username)


class EventTest(TestCase):
    """Cadastro de eventos com preço, capacidade e cota."""

    def test_accepts_free_event_with_default_quota(self) -> None:
        """Aceite preço zero e aplique a cota padrão de quatro ingressos."""
        event = Event("evento-1", "Show", STARTS_AT, 0, 1)
        self.assertEqual(event.account_limit, 4)

    def test_rejects_invalid_event_data(self) -> None:
        """Recuse nome vazio, preço negativo, capacidade ou cota zerada."""
        invalid_events = (
            {"name": "  "},
            {"price_cents": -1},
            {"capacity": 0},
            {"account_limit": 0},
        )
        for changes in invalid_events:
            data = {
                "id": "evento-1", "name": "Show", "starts_at": STARTS_AT,
                "price_cents": 2500, "capacity": 16, **changes,
            }
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                Event(**data)


class OrderRequestTest(TestCase):
    """Solicitação de compra recebida pelo checkout."""

    def test_rejects_non_positive_or_non_integer_quantity(self) -> None:
        """Recuse zero, negativos, frações, texto, booleano e excesso."""
        for quantity in (0, -1, 1.5, "2", True, 2**63):
            with self.subTest(quantity=quantity), self.assertRaises(ValueError):
                OrderRequest("pedido-1", "conta-1", "venda-1", quantity)

    def test_keeps_request_without_network(self) -> None:
        """Mantenha a rede vazia quando a venda não pede esse sinal."""
        request = OrderRequest("pedido-1", "conta-1", "venda-1", 2)
        self.assertIsNone(request.network_label)


class SaleAndOrderTotalsTest(TestCase):
    """Valores derivados dos saldos da venda e do pedido."""

    def test_sold_quantity_excludes_available_and_reserved(self) -> None:
        """Calcule os vendidos sem contar estoque livre nem reservado."""
        sale = SaleSession(
            "venda-1", "evento-1", initial_capacity=16,
            available_quantity=10, account_limit=4, reserved_quantity=2,
        )
        self.assertEqual(sale.sold_quantity, 4)

    def test_order_total_is_unit_price_times_quantity(self) -> None:
        """Multiplique o preço unitário pela quantidade pedida."""
        order = Order(
            OrderRequest("pedido-1", "conta-1", "venda-1", 3),
            unit_price_cents=2500, status=OrderStatus.CONFIRMED,
            refusal_reason=None, created_at=STARTS_AT,
        )
        self.assertEqual(order.total_cents, 7500)
