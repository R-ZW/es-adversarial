"""Leitura de campos usados nos formulários da bilheteria."""

import re

from starlette.datastructures import FormData


def form_text(form: FormData, name: str) -> str:
    """Leia o texto informado para um campo simples."""
    value = form.get(name)
    return value if isinstance(value, str) else ""


def positive_integer(value: str, label: str) -> int:
    """Leia um inteiro positivo representável no SQLite."""
    if re.fullmatch(r"[0-9]{1,19}", value):
        number = int(value)
        if 1 <= number < 2**63:
            return number
    raise ValueError(f"{label} deve ser um número inteiro positivo.")
