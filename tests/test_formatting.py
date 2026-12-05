"""Testes da formatação de valores, mensagens e campos da interface."""

from datetime import UTC, datetime
from unittest import TestCase

from scalper_obliterator_3000.domain.models import (
    Order,
    OrderRequest,
    OrderStatus,
    RefusalReason,
)
from scalper_obliterator_3000.presentation.formatting import (
    format_order_status,
    format_reais,
    format_shared_network,
    parse_price_cents,
)
from scalper_obliterator_3000.presentation.web.forms import positive_integer


def order_with(
    status: OrderStatus, reason: RefusalReason | None = None,
) -> Order:
    """Monte um pedido mínimo com o desfecho informado."""
    return Order(
        OrderRequest("pedido-1", "conta-1", "venda-1", 1),
        unit_price_cents=2500, status=status, refusal_reason=reason,
        created_at=datetime(2026, 12, 5, 18, 0, tzinfo=UTC),
    )


class MoneyTest(TestCase):
    """Valores em centavos mostrados e lidos pela bilheteria."""

    def test_formats_cents_as_reais(self) -> None:
        """Mostre reais e centavos com vírgula e dois dígitos."""
        self.assertEqual(format_reais(2500), "R$ 25,00")
        self.assertEqual(format_reais(5), "R$ 0,05")

    def test_parses_price_with_comma_or_dot(self) -> None:
        """Converta o preço de face para centavos sem arredondar."""
        cases = {"49,90": 4990, "49.9": 4990, "0": 0, "10": 1000}
        for text, cents in cases.items():
            with self.subTest(text=text):
                self.assertEqual(parse_price_cents(text), cents)

    def test_rejects_invalid_prices(self) -> None:
        """Recuse negativo, separador de milhar, letras e campo vazio."""
        for text in ("-1", "1,234", "abc", ""):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_price_cents(text)


class OrderStatusMessageTest(TestCase):
    """Mensagens que o comprador lê depois do checkout."""

    def test_describes_each_outcome(self) -> None:
        """Associe cada estado e motivo de recusa à sua mensagem."""
        cases = (
            (OrderStatus.CONFIRMED, None, "Compra confirmada"),
            (OrderStatus.IN_REVIEW, None, "Compra em análise"),
            (
                OrderStatus.AWAITING_VERIFICATION, None,
                "Aguardando verificação de titular",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.ACCOUNT_LIMIT,
                "Pedido recusado por exceder o limite da conta",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.INSUFFICIENT_STOCK,
                "Pedido recusado por falta de ingressos",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.HOLDER_LIMIT,
                "Limite do titular atingido",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.VERIFICATION_FAILED,
                "Não foi possível verificar o titular",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.RESERVATION_EXPIRED,
                "Reserva expirada",
            ),
            (
                OrderStatus.REFUSED, RefusalReason.REVIEW_REJECTED,
                "Pedido recusado após análise",
            ),
        )
        for status, reason, message in cases:
            with self.subTest(status=status, reason=reason):
                self.assertEqual(
                    format_order_status(order_with(status, reason)), message,
                )

    def test_review_message_hides_detection_criteria(self) -> None:
        """Não revele ao comprador que a rede motivou a análise (P4)."""
        message = format_order_status(order_with(OrderStatus.IN_REVIEW))
        self.assertNotIn("rede", message.lower())
        self.assertNotIn("IP", message)


class SharedNetworkTest(TestCase):
    """Descrição do sinal de rede na revisão administrativa."""

    def test_describes_ip_and_fictional_networks(self) -> None:
        """Separe o IP observado da rede fictícia da demonstração."""
        self.assertEqual(
            format_shared_network("ip:10.0.0.1"),
            ("IP compartilhado", "10.0.0.1"),
        )
        self.assertEqual(
            format_shared_network("rede-praca"),
            ("Rede fictícia compartilhada", "rede-praca"),
        )
        self.assertEqual(
            format_shared_network(None),
            ("Rede fictícia compartilhada", "Indisponível"),
        )


class PositiveIntegerTest(TestCase):
    """Campos numéricos dos formulários."""

    def test_reads_positive_integer(self) -> None:
        """Converta o texto de um inteiro positivo."""
        self.assertEqual(positive_integer("3", "Quantidade"), 3)

    def test_rejects_invalid_numbers_with_field_name(self) -> None:
        """Recuse zero, sinal, fração, letras e números grandes demais."""
        for value in ("0", "-1", "1.5", "a", "9" * 20):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "^Quantidade deve ser"),
            ):
                positive_integer(value, "Quantidade")
