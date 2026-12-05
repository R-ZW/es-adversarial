"""Testes das opções de rede aceitas ao iniciar a bilheteria web."""

from argparse import ArgumentTypeError
from unittest import TestCase

from web import allowed_hostname, trusted_proxy_network


class AllowedHostnameTest(TestCase):
    """Nomes adicionais aceitos pelo filtro de hosts."""

    def test_accepts_hostname_or_ipv4(self) -> None:
        """Aceite nomes de host e IPv4, sempre em minúsculas."""
        self.assertEqual(allowed_hostname("192.168.1.50"), "192.168.1.50")
        self.assertEqual(allowed_hostname("Bilheteria.Local"), "bilheteria.local")

    def test_rejects_scheme_port_and_wildcard(self) -> None:
        """Recuse esquema, porta, curinga e rótulo vazio."""
        for value in ("http://bilheteria", "bilheteria:8000", "*.local", "a..b"):
            with self.subTest(value=value), self.assertRaises(ArgumentTypeError):
                allowed_hostname(value)


class TrustedProxyTest(TestCase):
    """Proxies cujos cabeçalhos de encaminhamento são aceitos."""

    def test_accepts_ip_or_network(self) -> None:
        """Aceite um IP isolado ou uma rede CIDR explícita."""
        self.assertEqual(trusted_proxy_network("10.0.0.1"), "10.0.0.1/32")
        self.assertEqual(trusted_proxy_network("10.0.0.0/8"), "10.0.0.0/8")

    def test_rejects_names_and_networks_with_host_bits(self) -> None:
        """Recuse nomes e redes escritas com o endereço de um host."""
        for value in ("proxy", "10.0.0.1/8"):
            with self.subTest(value=value), self.assertRaises(ArgumentTypeError):
                trusted_proxy_network(value)
