# Resultados por semente e por rodada

[📖 README](../../../README.md) · [📘 Trabalho 1 — Relatório completo](../../trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](../../trabalho-2.md) · **[📊 Resultados por semente e por rodada](resultados.md)**

## Execuções e interrupções

| Semente | Configuração | Registro por ID | Rodadas observadas | Incidentes |
| ---: | --- | --- | --- | --- |
| 11 | d1-fixa | [759ad45c478e4486988f16ca86e18d4c](registros/d1-fixa-11.json) | 2/2 | 1 tentativa(s) interrompida(s) |
| 11 | d3-fixa | [d20ed0b34bf04e7e8cee78c98b6ca771](registros/d3-fixa-11.json) | 2/2 | — |
| 11 | dois-agentes | [75aa4eafd1d14907af1766a8906a7475](registros/dois-agentes-11.json) | 3/3 | 1 tentativa(s) interrompida(s) |
| 23 | d1-fixa | [ba8d5fb0f267427d8b3bc421b09cc608](registros/d1-fixa-23.json) | 2/2 | — |
| 23 | d3-fixa | [352feffdd63d43efb40b3f727978f96d](registros/d3-fixa-23.json) | 2/2 | — |
| 23 | dois-agentes | [ace069e6e2df457793499b6cd7dcc00d](registros/dois-agentes-23.json) | 3/3 | — |
| 42 | d1-fixa | [818340e07f2348f58079e84ff99be7d1](registros/d1-fixa-42.json) | 2/2 | — |
| 42 | d3-fixa | [3dd9a3886a3d4e1e8cd738bbe46af8c7](registros/d3-fixa-42.json) | 2/2 | — |
| 42 | dois-agentes | [747342155a1f4219b6ad0b2e734813eb](registros/dois-agentes-42.json) | 3/3 | 1 tentativa(s) interrompida(s) |
| 71 | d1-fixa | [73198591b0684ceca1bb867310863a87](registros/d1-fixa-71.json) | 2/2 | — |
| 71 | d3-fixa | [c2f25c0ed9e94fe2b9e82c30023fffb4](registros/d3-fixa-71.json) | 2/2 | — |
| 71 | dois-agentes | [9592ddff983c4c76b06f7d9e3fa7b137](registros/dois-agentes-71.json) | 3/3 | — |
| 97 | d1-fixa | [b15a87ad6fe14dd5b7dccfd742d8cc60](registros/d1-fixa-97.json) | 2/2 | — |
| 97 | d3-fixa | [f18f1f81eca240678224800b318efbd5](registros/d3-fixa-97.json) | 2/2 | — |
| 97 | dois-agentes | [6851b357e6be43219c7931b4179178e3](registros/dois-agentes-97.json) | 3/3 | — |

Os horários, fases salvas e tentativas de cada ID estão no [manifesto](execucoes.json).

## Comparação controlada D1 × D3

As colunas de cada política mostram margem de compra, ação e quantidade, sinal e desfecho próprio.

| Semente | Rodada | D1 fixa | D3 fixa | Comparação do par |
| ---: | ---: | --- | --- | --- |
| 11 | 1 | 2 · compra 2 · `stock` · confirmado | 2 · compra 2 · `stock` · verificação → confirmado | Mesma ação e quantidade |
| 11 | 2 | 2 · compra 2 · `order_outcome` · confirmado | 2 · compra 2 · `order_outcome` · verificação → confirmado | Mesma ação e quantidade |
| 23 | 1 | 2 · compra 2 · `stock` · confirmado | 2 · compra 2 · `stock` · verificação → confirmado | Mesma ação e quantidade |
| 23 | 2 | 2 · compra 2 · `order_outcome` · confirmado | 2 · compra 2 · `order_outcome` · verificação → confirmado | Mesma ação e quantidade |
| 42 | 1 | 2 · compra 2 · `stock` · confirmado | 2 · compra 2 · `stock` · verificação → confirmado | Mesma ação e quantidade |
| 42 | 2 | 2 · compra 2 · `order_outcome` · confirmado | 2 · compra 2 · `order_outcome` · verificação → confirmado | Mesma ação e quantidade |
| 71 | 1 | 2 · compra 2 · `stock` · confirmado | 2 · compra 2 · `stock` · verificação → confirmado | Mesma ação e quantidade |
| 71 | 2 | 2 · compra 2 · `order_outcome` · confirmado | 2 · compra 2 · `order_outcome` · verificação → confirmado | Mesma ação e quantidade |
| 97 | 1 | 2 · compra 2 · `stock` · confirmado | 2 · compra 2 · `stock` · verificação → confirmado | Mesma ação e quantidade |
| 97 | 2 | 2 · compra 2 · `order_outcome` · confirmado | 2 · compra 2 · `order_outcome` · verificação → confirmado | Mesma ação e quantidade |

Resumo dos dez pares planejados.

- Mesma ação e quantidade: 10.

## Venda com dois agentes

| Semente | Rodada | Política aplicada | Margem · ação · sinal · desfecho | Sinal do Defensor | Política seguinte |
| ---: | ---: | --- | --- | --- | --- |
| 11 | 1 | D3 | 2 · compra 2 · `stock` · verificação → confirmado | `concentration` | D3 |
| 11 | 2 | D3 | 2 · compra 2 · `last_order` · verificação → confirmado | `concentration` | D3 |
| 11 | 3 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D3 |
| 23 | 1 | D3 | 2 · compra 2 · `stock` · verificação → confirmado | `concentration` | D3 |
| 23 | 2 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D2 |
| 23 | 3 | D2 | 2 · compra 2 · `policy_change` · confirmado | `concentration` | D1 |
| 42 | 1 | D3 | 2 · compra 2 · `stock` · verificação → confirmado | `verification_cost` | D3 |
| 42 | 2 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D3 |
| 42 | 3 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D3 |
| 71 | 1 | D3 | 2 · compra 2 · `stock` · verificação → confirmado | `verification_cost` | D3 |
| 71 | 2 | D3 | 2 · compra 2 · `last_order` · verificação → confirmado | `concentration` | D1 |
| 71 | 3 | D1 | 2 · compra 2 · `policy_change` · confirmado | `concentration` | D2 |
| 97 | 1 | D3 | 2 · compra 2 · `stock` · verificação → confirmado | `verification_cost` | D3 |
| 97 | 2 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D3 |
| 97 | 3 | D3 | 2 · compra 2 · `order_outcome` · verificação → confirmado | `concentration` | D3 |

## Métricas das janelas concluídas

Cada célula mostra média das razões por execução, faixa observada, número de amostras válidas e numerador/denominador somados. A faixa usa mínimo e máximo com pelo menos duas amostras. Para cada medida, entram só janelas completas e com denominador positivo. A janela com dois agentes usa três rodadas. As duas defesas fixas usam duas rodadas.

| Medida | D1 fixa · rodadas 1–2 | D3 fixa · rodadas 1–2 | Dois agentes · rodadas 1–3 |
| --- | --- | --- | --- |
| Ingressos confirmados entre unidades solicitadas em pedidos | 100,0% · 100,0% a 100,0% · n=5 · 35/35 | 100,0% · 100,0% a 100,0% · n=5 · 35/35 | 100,0% · 100,0% a 100,0% · n=5 · 50/50 |
| Fatia de ingressos da demanda coordenada | 57,1% · 57,1% a 57,1% · n=5 · 20/35 | 57,1% · 57,1% a 57,1% · n=5 · 20/35 | 60,0% · 60,0% a 60,0% · n=5 · 30/50 |
| Fatia de ingressos da demanda legítima | 42,9% · 42,9% a 42,9% · n=5 · 15/35 | 42,9% · 42,9% a 42,9% · n=5 · 15/35 | 40,0% · 40,0% a 40,0% · n=5 · 20/50 |
| Pedidos em revisão | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 0,0% · 0,0% a 0,0% · n=5 · 0/35 |
| Pedidos legítimos em revisão | 0,0% · 0,0% a 0,0% · n=5 · 0/15 | 0,0% · 0,0% a 0,0% · n=5 · 0/15 | 0,0% · 0,0% a 0,0% · n=5 · 0/20 |
| Contestações enviadas sobre revisões | — · n=0 · 0/0 | — · n=0 · 0/0 | — · n=0 · 0/0 |
| Pedidos confirmados após contestação aprovada | — · n=0 · 0/0 | — · n=0 · 0/0 | — · n=0 · 0/0 |
| Pedidos com verificação exigida | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 100,0% · 100,0% a 100,0% · n=5 · 25/25 | 88,6% · 71,4% a 100,0% · n=5 · 31/35 |
| Pedidos legítimos com verificação exigida | 0,0% · 0,0% a 0,0% · n=5 · 0/15 | 100,0% · 100,0% a 100,0% · n=5 · 15/15 | 90,0% · 75,0% a 100,0% · n=5 · 18/20 |
| Falhas sobre pedidos com verificação | — · n=0 · 0/0 | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 0,0% · 0,0% a 0,0% · n=5 · 0/31 |
| Pedidos recusados | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 0,0% · 0,0% a 0,0% · n=5 · 0/25 | 0,0% · 0,0% a 0,0% · n=5 · 0/35 |
| Pedidos legítimos recusados | 0,0% · 0,0% a 0,0% · n=5 · 0/15 | 0,0% · 0,0% a 0,0% · n=5 · 0/15 | 0,0% · 0,0% a 0,0% · n=5 · 0/20 |
| Parcela do orçamento inicial gasta (centavos) | 36,4% · 36,4% a 36,4% · n=5 · 50000/137500 | 36,4% · 36,4% a 36,4% · n=5 · 50000/137500 | 54,5% · 54,5% a 54,5% · n=5 · 75000/137500 |
