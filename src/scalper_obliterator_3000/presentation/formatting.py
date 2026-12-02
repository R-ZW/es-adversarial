"""Formatação de valores para a interface da bilheteria."""


def format_reais(price_cents: int) -> str:
    """Exiba um valor em reais a partir de centavos inteiros."""
    reais, cents = divmod(price_cents, 100)
    return f"R$ {reais},{cents:02d}"
