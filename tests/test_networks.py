"""Testes dos identificadores de rede usados na revisão por rede."""

from unittest import TestCase

from scalper_obliterator_3000.domain.models import OrderRequest
from scalper_obliterator_3000.domain.networks import (
    fictional_network_label,
    ip_network_label,
)


class IpNetworkLabelTest(TestCase):
    """IP observado pelo servidor no modo real."""

    def test_labels_ipv4_address(self) -> None:
        """Identifique o IPv4 com o prefixo da origem do sinal."""
        self.assertEqual(ip_network_label("203.0.113.7"), "ip:203.0.113.7")

    def test_maps_ipv4_mapped_ipv6_to_ipv4(self) -> None:
        """Trate o IPv4 mapeado em IPv6 como o mesmo endereço IPv4."""
        self.assertEqual(
            ip_network_label("::ffff:203.0.113.7"), "ip:203.0.113.7",
        )

    def test_normalizes_ipv6_and_drops_zone(self) -> None:
        """Compacte o IPv6 e descarte a zona da interface local."""
        self.assertEqual(ip_network_label("FE80::0001%eth0"), "ip:fe80::1")

    def test_rejects_invalid_address(self) -> None:
        """Recuse texto que não é um endereço IP."""
        with self.assertRaises(ValueError):
            ip_network_label("300.1.1.1")


class FictionalNetworkLabelTest(TestCase):
    """Rede fictícia informada na demonstração."""

    def test_normalizes_case_and_spaces(self) -> None:
        """Guarde o rótulo sem espaços nas bordas e em minúsculas."""
        self.assertEqual(fictional_network_label(" Rede-Praca "), "rede-praca")

    def test_accepts_label_up_to_40_characters(self) -> None:
        """Aceite o maior rótulo permitido."""
        self.assertEqual(fictional_network_label("a" * 40), "a" * 40)

    def test_rejects_invalid_labels(self) -> None:
        """Recuse rótulo vazio, com acento, com espaço interno ou longo."""
        for label in ("", "praça", "rede praca", "a" * 41):
            with self.subTest(label=label), self.assertRaises(ValueError):
                fictional_network_label(label)


class OrderNetworkTest(TestCase):
    """Normalização da rede dentro da solicitação de compra."""

    def test_normalizes_ip_label_in_request(self) -> None:
        """Converta o IP do pedido para a mesma forma usada na correlação."""
        request = OrderRequest(
            "pedido-1", "conta-1", "venda-1", 1, " IP:::ffff:10.0.0.1 ",
        )
        self.assertEqual(request.network_label, "ip:10.0.0.1")

    def test_normalizes_fictional_label_in_request(self) -> None:
        """Converta a rede fictícia do pedido para minúsculas."""
        request = OrderRequest("pedido-1", "conta-1", "venda-1", 1, "Rede-Praca")
        self.assertEqual(request.network_label, "rede-praca")

    def test_rejects_invalid_ip_in_request(self) -> None:
        """Recuse um pedido com prefixo de IP e endereço inválido."""
        with self.assertRaises(ValueError):
            OrderRequest("pedido-1", "conta-1", "venda-1", 1, "ip:rede-praca")
