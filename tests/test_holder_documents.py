"""Testes da validação do CPF na conferência documental."""

from unittest import TestCase

from scalper_obliterator_3000.domain.holder_documents import normalize_cpf

VALID_CPF = "529.982.247-25"
VALID_DIGITS = "52998224725"


class NormalizeCpfTest(TestCase):
    """CPF informado pelo administrador na portaria do modo real."""

    def test_accepts_digits_only(self) -> None:
        """Aceite os onze dígitos sem pontuação."""
        self.assertEqual(normalize_cpf(VALID_DIGITS), VALID_DIGITS)

    def test_accepts_formatted_cpf_with_spaces(self) -> None:
        """Aceite o CPF pontuado e retire os espaços das bordas."""
        self.assertEqual(normalize_cpf(f" {VALID_CPF} "), VALID_DIGITS)

    def test_accepts_another_valid_cpf(self) -> None:
        """Calcule os dois dígitos verificadores de outro CPF válido."""
        self.assertEqual(normalize_cpf("111.444.777-35"), "11144477735")

    def test_rejects_wrong_check_digits(self) -> None:
        """Recuse o CPF com dígito verificador alterado."""
        with self.assertRaisesRegex(ValueError, "dígitos verificadores"):
            normalize_cpf("529.982.247-26")

    def test_rejects_repeated_digits(self) -> None:
        """Recuse sequências repetidas, mesmo com verificadores coerentes."""
        with self.assertRaisesRegex(ValueError, "dígitos verificadores"):
            normalize_cpf("111.111.111-11")

    def test_rejects_malformed_values(self) -> None:
        """Recuse pontuação parcial, tamanho errado e letras."""
        for value in ("529982247-25", "5299822472", "529.982.247-2a", ""):
            with (
                self.subTest(value=value),
                self.assertRaisesRegex(ValueError, "11 dígitos"),
            ):
                normalize_cpf(value)
