"""Normalização do documento usado na conferência administrativa."""

import re

ADMINISTRATIVE_HOLDER_PREFIX = "cpf:"


def normalize_cpf(value: str) -> str:
    """Obtenha os onze dígitos de um CPF com verificação válida."""
    value = value.strip()
    pattern = r"[0-9]{11}|[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}"
    if not re.fullmatch(pattern, value):
        raise ValueError("Informe um CPF válido com 11 dígitos.")
    digits = value.replace(".", "").replace("-", "")
    if len(set(digits)) == 1 or digits[9:] != (
        _check_digit(digits[:9]) + _check_digit(digits[:10])
    ):
        raise ValueError("Confira os dígitos verificadores do CPF.")
    return digits


def _check_digit(base: str) -> str:
    """Calcule um dígito verificador pelo módulo 11."""
    weights = range(len(base) + 1, 1, -1)
    weighted_sum = sum(
        int(digit) * weight for digit, weight in zip(base, weights)
    )
    result = (weighted_sum * 10) % 11
    return str(result % 10)
