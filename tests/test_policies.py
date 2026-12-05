"""Testes da regra de aceitação do pedido e do código de titular fictício."""

from unittest import TestCase

from scalper_obliterator_3000.domain.models import RefusalReason
from scalper_obliterator_3000.domain.policies import (
    evaluate_order,
    verify_synthetic_holder,
)


class EvaluateOrderTest(TestCase):
    """Cota por conta e estoque disponível no momento do pedido."""

    def evaluate(
        self, requested: int, purchased: int, available: int = 16,
    ) -> RefusalReason | None:
        """Avalie um pedido na venda padrão, com cota de quatro."""
        return evaluate_order(
            requested_quantity=requested, purchased_quantity=purchased,
            account_limit=4, available_quantity=available,
        )

    def test_accepts_order_within_quota_and_stock(self) -> None:
        """Aceite o pedido que cabe na cota e no estoque."""
        self.assertIsNone(self.evaluate(requested=2, purchased=1))

    def test_accepts_order_that_reaches_the_quota(self) -> None:
        """Aceite a compra que completa exatamente a cota da conta."""
        self.assertIsNone(self.evaluate(requested=1, purchased=3))

    def test_adds_previous_purchases_to_the_quota(self) -> None:
        """Recuse o pedido que, somado às compras anteriores, passa da cota."""
        self.assertIs(
            self.evaluate(requested=3, purchased=2),
            RefusalReason.ACCOUNT_LIMIT,
        )

    def test_refuses_quantity_above_available_stock(self) -> None:
        """Recuse a compra maior que o estoque restante."""
        self.assertIs(
            self.evaluate(requested=3, purchased=0, available=2),
            RefusalReason.INSUFFICIENT_STOCK,
        )

    def test_reports_quota_before_stock(self) -> None:
        """Informe a cota quando o pedido excede a cota e o estoque."""
        self.assertIs(
            self.evaluate(requested=5, purchased=0, available=1),
            RefusalReason.ACCOUNT_LIMIT,
        )


class SyntheticHolderTest(TestCase):
    """Código usado pelo verificador local da demonstração."""

    def test_normalizes_case_and_spaces(self) -> None:
        """Aceite o código com espaços e maiúsculas na forma normalizada."""
        self.assertEqual(verify_synthetic_holder(" Titular-Ana "), "titular-ana")

    def test_accepts_suffix_up_to_32_characters(self) -> None:
        """Aceite o maior sufixo permitido depois do prefixo."""
        code = "titular-" + "a" * 32
        self.assertEqual(verify_synthetic_holder(code), code)

    def test_rejects_missing_or_invalid_codes(self) -> None:
        """Recuse ausência, prefixo errado, sufixo vazio, longo ou acentuado."""
        codes = (None, "ana", "titular-", "titular-" + "a" * 33, "titular-joão")
        for code in codes:
            with self.subTest(code=code):
                self.assertIsNone(verify_synthetic_holder(code))
