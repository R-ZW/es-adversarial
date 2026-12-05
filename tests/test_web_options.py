"""Testes das opções de rede aceitas ao iniciar a bilheteria web."""

from argparse import ArgumentTypeError
from unittest import TestCase

from web import allowed_hostname, port_number, trusted_proxy_network


class PortNumberTest(TestCase):
    """Porta em que o servidor escuta."""

    def test_accepts_ports_from_1_to_65535(self) -> None:
        """Aceite as portas usadas no README e os limites da faixa."""
        for value, port in (("1", 1), ("8001", 8001), ("65535", 65535)):
            with self.subTest(value=value):
                self.assertEqual(port_number(value), port)

    def test_rejects_ports_outside_the_range(self) -> None:
        """Recuse zero, negativos, valores acima da faixa e texto."""
        for value in ("0", "-1", "65536", "8000.5", "porta", ""):
            with self.subTest(value=value), self.assertRaises(ArgumentTypeError):
                port_number(value)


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
