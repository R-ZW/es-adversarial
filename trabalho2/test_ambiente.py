"""Testes do ambiente: cada regra do Trabalho 1, o estoque e o estado entre rodadas."""
import json
import os
import tempfile
import unittest

from ambiente import Plataforma


class TestPlataforma(unittest.TestCase):
    def test_d1_limita_a_quatro_ingressos_por_conta(self):
        p = Plataforma()
        p.criar_conta("a")
        self.assertEqual(p.comprar("a", 6, "10.0.0.1"), {"status": "limitada", "ingressos": 4})
        self.assertEqual(p.comprar("a", 1, "10.0.0.1")["motivo"], "limite por conta atingido")

    def test_d2_retem_a_segunda_conta_no_mesmo_ip(self):
        p = Plataforma()
        p.criar_conta("a")
        p.criar_conta("b")
        p.ligar_controle("D2")
        self.assertEqual(p.comprar("a", 4, "10.0.0.1")["status"], "confirmada")
        retida = p.comprar("b", 4, "10.0.0.1")
        self.assertEqual(retida["status"], "retida")
        self.assertNotIn("IP", str(retida))  # P4: a resposta não entrega o critério
        self.assertEqual(p.comprar("b", 4, "10.0.0.2")["status"], "confirmada")  # trocar de rede passa
        self.assertEqual(p.observar()["ips_com_varias_contas"], {"10.0.0.1": 2})

    def test_d3_recusa_conta_sem_documento_ou_com_documento_repetido(self):
        p = Plataforma()
        p.criar_conta("a", "111")
        p.criar_conta("b", "111")
        p.criar_conta("c")
        p.criar_conta("d", "222")
        p.ligar_controle("D3")
        for conta in ("a", "b", "c"):
            self.assertEqual(p.comprar(conta, 1, "10.0.0.1")["motivo"], "identidade não verificada")
        self.assertEqual(p.comprar("d", 1, "10.0.0.2")["status"], "confirmada")
        self.assertEqual(p.observar()["documentos_repetidos"], 1)

    def test_estoque_acaba(self):
        p = Plataforma(estoque=5)
        for conta in ("a", "b", "c"):
            p.criar_conta(conta)
        p.comprar("a", 4, "10.0.0.1")
        self.assertEqual(p.comprar("b", 4, "10.0.0.2"), {"status": "limitada", "ingressos": 1})
        self.assertEqual(p.comprar("c", 1, "10.0.0.3")["motivo"], "esgotado")

    def test_estado_continua_entre_rodadas(self):
        p = Plataforma(estoque=10)
        p.criar_conta("a")
        p.comprar("a", 3, "10.0.0.1")
        resumo = p.nova_rodada()
        self.assertEqual(resumo["compras"], {"confirmada": 1})
        self.assertEqual((p.rodada, p.estoque), (2, 7))
        self.assertEqual(p.comprar("a", 3, "10.0.0.1"), {"status": "limitada", "ingressos": 1})

    def test_registro_salvo_em_json(self):
        p = Plataforma()
        p.criar_conta("a")
        p.comprar("a", 2, "10.0.0.1")
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "registro.json")
            p.salvar_registro(caminho)
            with open(caminho, encoding="utf-8") as f:
                registro = json.load(f)
        self.assertEqual([r["acao"] for r in registro], ["criar_conta", "comprar"])
        self.assertEqual(registro[1]["resposta"]["status"], "confirmada")


if __name__ == "__main__":
    unittest.main()
