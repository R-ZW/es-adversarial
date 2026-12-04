# Evidências do experimento

As duas execuções de referência usam uma venda fictícia de 16 ingressos a R$ 25,00, cota inicial de quatro por conta, política inicial D2 e semente 42. Cada execução tem quatro rodadas. A semente define as entradas e a ordem de chegada. O JSON registra as escolhas que o modelo fez nessas execuções.

A avaliação complementar usa o cenário **Demanda em várias rodadas**. Ela reúne a comparação entre aberturas sob D1 e D3 e uma nova venda com decisões dos dois agentes ao longo das rodadas. [Protocolo e registros da comparação](comparacao-politicas/README.md)

## Métricas

| Campo em `metrics` | Numerador | Denominador |
| --- | --- | --- |
| `coordinated_confirmed_units` | Ingressos confirmados de participantes rotulados como demanda coordenada. | Todos os ingressos confirmados. |
| `held_legitimate_orders` | Pedidos legítimos que entraram em revisão por rede. | Todos os pedidos legítimos registrados. |
| `reversed_reviews` | Pedidos retidos que terminaram confirmados após contestação aprovada. | Revisões com decisão registrada. |
| `required_verifications` | Pedidos cujo resultado inicial exigiu verificação de titular. | Todos os pedidos registrados. |

As métricas usam as rodadas enumeradas em `completed_rounds`. Um denominador zero aparece com `ratio: null`. Os rótulos sintéticos ficam em `evaluation_labels` e servem ao cálculo. As observações por papel estão em cada rodada.

## Resultados de referência

| Métrica | [Demanda concentrada](demanda-concentrada.json) | [Rede compartilhada](rede-compartilhada.json) |
| --- | ---: | ---: |
| Ingressos confirmados destinados à demanda coordenada | 7/13 (53,8%) | 3/13 (23,1%) |
| Pedidos legítimos retidos | 0/2 (0%) | 1/5 (20%) |
| Revisões revertidas | 0/0 (sem amostra) | 1/1 (100%) |
| Pedidos com verificação exigida | 0/6 (0%) | 0/6 (0%) |

Ambas as execuções tiveram seis pedidos e emitiram 13 ingressos. Como a classificação da demanda e a configuração de rede variam entre os cenários, a comparação das proporções é descritiva.

- **Demanda concentrada.** Na rodada 1, o Defensor observou que o maior comprador tinha 3 dos 9 ingressos confirmados e que a fila estava vazia. Citou a concentração por comprador para mudar de D2 para D1. A rodada 2 aplicou D1, começou com sete ingressos e confirmou um pedido de duas unidades. O indicador do agente é por comprador. A classificação coordenada é conhecida pelo avaliador.
- **Rede compartilhada.** A primeira rodada registrou uma retenção por rede que terminou confirmada após contestação. O Defensor citou a aprovação para manter D2. O valor acumulado de uma revisão e uma contestação aprovada permaneceu nas observações seguintes, enquanto os pedidos das rodadas 2–4 vieram de redes distintas. Esses dados esclarecem por que as observações posteriores acrescentaram pouco sobre o custo da revisão por rede.
- **Revendedor.** Nos dois cenários, comprou três unidades na primeira rodada e passou a aguardar após consumir o orçamento. O sinal citado foi `budget`, e a observação seguinte registra orçamento zero.

## Como ler as decisões

Em `policy_changes`, abra a rodada indicada em `observed_round` e confira o sinal, a justificativa e, quando houver, os IDs dos pedidos citados. Abra `applied_round` para verificar qual política governou o checkout seguinte. Em `buyer_changes`, compare a ação e o máximo permitido com a observação de orçamento, demanda, estoque e pedidos próprios.

Os registros públicos selecionam os campos dos desfechos e preservam identificadores fictícios. Arquivos de configuração local, histórico bruto das conversas, nomes de eventos, rótulos de rede e códigos de titular ficam fora da exportação. As justificativas passam por filtragem de padrões privados.
