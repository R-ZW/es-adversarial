# Evidências do experimento

[📖 README](../../README.md) · [📘 Trabalho 1 — Relatório completo](../trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](../trabalho-2.md) · **[📊 Evidências](README.md)**

As duas execuções de referência usam uma venda fictícia de 16 ingressos a R$ 25,00, cota inicial de quatro por conta, política inicial D2 e semente 42. Cada execução tem quatro rodadas. A semente define as entradas e a ordem de chegada. O JSON registra as escolhas que o modelo fez nessas execuções.

A avaliação complementar usa o cenário **Demanda em várias rodadas**. Ela reúne a comparação entre aberturas sob D1 e D3 e uma nova venda com decisões dos dois agentes ao longo das rodadas. [Protocolo e registros da comparação](comparacao-politicas/README.md)

O cenário **Demanda em seis rodadas** sustenta uma segunda comparação, com cinco sementes em cada configuração. O protocolo separa as duas rodadas sob D1 e D3 fixas das sequências em que o Defensor pode mudar de política. [Avaliação com cinco sementes](cinco-sementes/README.md)

## Gerar o relatório localmente

O [relatório das rodadas](relatorio.md) reúne as 22 exportações disponíveis. Consulte a linha do tempo para localizar mudanças de política, depois use o identificador de execução para encontrar ações, sinais, desfechos e os denominadores das medidas. A lista final liga cada linha ao JSON de origem.

Na raiz do repositório, informe um ou mais arquivos de exportação ao comando `report`. Ele lê os esquemas 1 e 2 e gera Markdown. Para imprimir no terminal, omita `--output`. O comando usa somente os JSONs informados, sem a chave Groq.

```powershell
uv run python src/main.py report docs/evidence/rede-compartilhada.json --output tmp/relatorio-rede.md

$exportacoes = @(Get-ChildItem -LiteralPath docs/evidence -Recurse -Filter '*.json' |
    Where-Object Name -notin 'protocolo.json', 'execucoes.json' |
    Sort-Object FullName | ForEach-Object FullName)
uv run python src/main.py report @exportacoes --output docs/evidence/relatorio.md
```

A segunda chamada reproduz o relatório consolidado. O manifesto e o protocolo são documentos complementares. As janelas e as condições experimentais estão descritas no [diagnóstico controlado](comparacao-politicas/README.md) e na [avaliação com cinco sementes](cinco-sementes/README.md).

## Métricas

O esquema 2 inclui `outcome_metrics` no total da execução e em cada rodada concluída. Em rodadas pendentes, `outcome_metrics` aparece como `null`. A tabela reúne as medidas sem combinar distribuição, custo e atrito em uma pontuação única. Cada razão informa `numerator`, `denominator` e `ratio`. Quando o denominador é zero, `ratio` vale `null`, o que representa ausência de amostra.

| Campo em `outcome_metrics` | Numerador | Denominador |
| --- | --- | --- |
| `confirmed_tickets.issued_units` | Unidades de pedidos confirmados. | Unidades de todos os pedidos registrados. |
| `confirmed_tickets.coordinated_share`, `legitimate_share` e `buyer_share` | Unidades confirmadas para demanda coordenada, demanda legítima ou a conta do Revendedor, respectivamente. | Unidades confirmadas. |
| `reviews.applied` | Pedidos que entraram em revisão por rede. | Pedidos registrados. |
| `reviews.legitimate_held` | Pedidos legítimos que entraram em revisão por rede. | Pedidos legítimos registrados. |
| `reviews.appeals_submitted` | Revisões com contestação enviada. | Pedidos em revisão ou que já passaram por revisão. |
| `reviews.reversed` | Pedidos confirmados após aprovação de contestação. | Revisões com decisão registrada. |
| `verifications.required` | Pedidos que exigiram verificação de titular. | Pedidos registrados. |
| `verifications.legitimate_required` | Pedidos legítimos que exigiram verificação. | Pedidos legítimos registrados. |
| `verifications.failed` | Pedidos com recusa por falha na verificação de titular. | Pedidos que exigiram verificação. |
| `refusals.all_orders` e `legitimate_orders` | Pedidos recusados no total ou entre os legítimos, respectivamente. | Pedidos registrados no grupo correspondente. |
| `refusals.by_reason` | Pedidos recusados por cada motivo registrado. | Pedidos recusados. |
| `payment.buyer_budget_used` | Centavos fictícios gastos pelo Revendedor em unidades confirmadas. | Orçamento inicial do Revendedor em centavos. |

Revisão, contestação e verificação representam etapas simuladas no checkout. Um mesmo pedido pode passar por mais de uma etapa. A recusa é o desfecho final do pedido. As proporções registram frequência de atrito. A execução não mede o tempo de atendimento, o esforço documental ou o lucro de revenda. Na visão por rodada, o pagamento informa a parcela do orçamento inicial usada naquela rodada.

Para obter o esquema 2 de uma execução salva localmente, use `uv run python src/main.py export ID_DA_EXECUCAO --output tmp/evidencia-v2.json`. As duas execuções de referência e o diagnóstico inicial D1 × D3 usam o esquema original. O lote com cinco sementes usa o esquema 2.

### Medidas do esquema original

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

Em `rounds[].decision_chain`, `action` guarda a proposta do Revendedor, a margem e os valores associados ao sinal citado. `response` reúne os desfechos do checkout e identifica o pedido da própria conta. `observation` liga a decisão do Defensor ao sinal, ao recorte e aos pedidos que ele citou. `next_decision` registra a proposta defensiva, a política aplicada ao estado da venda e a decisão do Revendedor na rodada seguinte quando já houver registro. Etapas pendentes aparecem como `null`.

`changes` compara rodadas consecutivas com os dados salvos. A quantidade é a diferença entre as propostas, e o desfecho próprio é comparado pelas etapas e pelo estado final do pedido. Os resumos `recent_rounds` ficam no registro de cada papel nas novas execuções. Cada um contém até duas rodadas concluídas anteriores à decisão. A cadeia pode ser reconstituída também ao exportar uma execução anterior.

Em `policy_changes`, abra a rodada indicada em `observed_round` e confira o sinal, a justificativa e, quando houver, os IDs dos pedidos citados. Abra `applied_round` para verificar qual política governou o checkout seguinte. Em `buyer_changes`, compare a ação e o máximo permitido com a observação de orçamento, demanda, estoque e pedidos próprios.

Os registros públicos selecionam os campos dos desfechos e preservam identificadores fictícios. Arquivos de configuração local, histórico bruto das conversas, nomes de eventos, rótulos de rede e códigos de titular ficam fora da exportação. As justificativas passam por filtragem de padrões privados.
