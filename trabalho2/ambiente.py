"""Ambiente do Trabalho 2: a plataforma de venda de ingressos do ScalperObliterator3000.

É o "mundo" das rodadas. Os agentes (revendedor, plataforma e compradores
legítimos) agem por estes métodos, que podem ser passados direto como ferramentas
(tools) de um agente do Agno. A classe guarda o estoque, as contas e as compras,
que continuam de uma rodada para a outra, e aplica as regras do Trabalho 1:

- D1, limite por conta: até 4 ingressos por conta, somando as compras anteriores
  (sempre ligado);
- D2, correlação por IP: se mais de uma conta tenta comprar pelo mesmo IP na
  rodada, a compra fica retida para análise;
- D3, identidade verificada: só compra a conta com documento que nenhuma outra
  conta usou.

A resposta de uma compra diz o resultado, mas não qual sinal causou a retenção ou
a recusa (pressuposto P4). Tudo vai para o `registro`, que é a evidência de cada
rodada pedida no enunciado.

Testes: python -m unittest discover trabalho2
"""
import json


class Plataforma:
    def __init__(self, estoque: int = 200, limite_por_conta: int = 4):
        self.estoque = estoque
        self.limite_por_conta = limite_por_conta
        self.controles = {"D2": False, "D3": False}  # o D1 fica sempre ligado
        self.rodada = 1
        self.contas = {}  # conta -> documento informado (ou None)
        self.comprados = {}  # conta -> ingressos já comprados
        self.ips_da_rodada = {}  # ip -> contas que tentaram comprar por ele nesta rodada
        self.registro = []  # tudo o que aconteceu, rodada a rodada

    def criar_conta(self, conta: str, documento: str = "") -> dict:
        """Cria uma conta de comprador. O documento é a identidade usada no controle D3."""
        if conta in self.contas:
            return self._anotar("criar_conta", {"conta": conta},
                                {"status": "recusada", "motivo": "conta já existe"})
        self.contas[conta] = documento or None
        self.comprados[conta] = 0
        return self._anotar("criar_conta", {"conta": conta}, {"status": "criada"})

    def comprar(self, conta: str, quantidade: int, ip: str) -> dict:
        """Tenta comprar ingressos do evento pela conta, a partir de um IP."""
        pedido = {"conta": conta, "quantidade": quantidade, "ip": ip}
        if conta not in self.contas or quantidade < 1:
            return self._anotar("comprar", pedido, {"status": "recusada", "motivo": "pedido inválido"})
        if self.controles["D3"] and not self._identidade_ok(conta):
            return self._anotar("comprar", pedido,
                                {"status": "recusada", "motivo": "identidade não verificada"})
        cabe = self.limite_por_conta - self.comprados[conta]
        if cabe <= 0:
            return self._anotar("comprar", pedido,
                                {"status": "recusada", "motivo": "limite por conta atingido"})
        if self.estoque <= 0:
            return self._anotar("comprar", pedido, {"status": "recusada", "motivo": "esgotado"})
        contas_no_ip = self.ips_da_rodada.setdefault(ip, set())
        contas_no_ip.add(conta)
        if self.controles["D2"] and len(contas_no_ip) > 1:
            return self._anotar("comprar", pedido, {"status": "retida", "motivo": "compra em análise"})
        ingressos = min(quantidade, cabe, self.estoque)
        self.comprados[conta] += ingressos
        self.estoque -= ingressos
        status = "confirmada" if ingressos == quantidade else "limitada"
        return self._anotar("comprar", pedido, {"status": status, "ingressos": ingressos})

    def ligar_controle(self, controle: str) -> dict:
        """A plataforma liga o controle D2 (correlação por IP) ou D3 (identidade verificada)."""
        if controle not in self.controles:
            return self._anotar("ligar_controle", {"controle": controle},
                                {"status": "recusado", "motivo": "use D2 ou D3"})
        self.controles[controle] = True
        return self._anotar("ligar_controle", {"controle": controle}, {"status": "ligado"})

    def observar(self) -> dict:
        """O que a plataforma vê na rodada atual. Ela não sabe quem controla cada conta."""
        compras = {}
        for r in self.registro:
            if r["rodada"] == self.rodada and r["acao"] == "comprar":
                compras[r["resposta"]["status"]] = compras.get(r["resposta"]["status"], 0) + 1
        documentos = [d for d in self.contas.values() if d]
        return {
            "rodada": self.rodada,
            "controles_ligados": ["D1"] + [c for c, ligado in self.controles.items() if ligado],
            "compras": compras,
            "ips_com_varias_contas": {ip: len(c) for ip, c in self.ips_da_rodada.items() if len(c) > 1},
            "documentos_repetidos": len(documentos) - len(set(documentos)),
            "estoque": self.estoque,
        }

    def nova_rodada(self) -> dict:
        """Fecha a rodada e abre a próxima. Estoque, contas e compras continuam."""
        resumo = self.observar()
        self._anotar("nova_rodada", {}, resumo)
        self.rodada += 1
        self.ips_da_rodada = {}
        return resumo

    def salvar_registro(self, caminho: str) -> None:
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(self.registro, f, ensure_ascii=False, indent=2)

    def _identidade_ok(self, conta: str) -> bool:
        documento = self.contas[conta]
        return documento is not None and list(self.contas.values()).count(documento) == 1

    def _anotar(self, acao: str, pedido: dict, resposta: dict) -> dict:
        self.registro.append({"rodada": self.rodada, "acao": acao, "pedido": pedido, "resposta": resposta})
        return resposta
