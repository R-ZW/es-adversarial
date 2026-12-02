"""Identificadores de rede usados na correlação do checkout."""

import re
from ipaddress import IPv6Address, ip_address

IP_LABEL_PREFIX = "ip:"


def ip_network_label(host: str) -> str:
    """Normalize o IP observado e identifique a origem do sinal."""
    address = ip_address(host)
    if isinstance(address, IPv6Address):
        address = address.ipv4_mapped or IPv6Address(int(address))
    return f"{IP_LABEL_PREFIX}{address}"


def fictional_network_label(value: str) -> str:
    """Valide o rótulo de rede fornecido em uma demonstração."""
    label = value.strip().lower()
    if not re.fullmatch(r"[a-z0-9_-]{1,40}", label):
        raise ValueError(
            "Use até 40 letras sem acento, números, hífens "
            "ou sublinhados para a rede fictícia."
        )
    return label
