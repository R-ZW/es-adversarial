# Relatório das rodadas adversariais

[📖 README](../../README.md) · [📘 Trabalho 1 — Relatório completo](../trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](../trabalho-2.md) · **[📊 Relatório das rodadas](#relatório-das-rodadas-adversariais)**

O relatório reúne **22 vendas** e **51 rodadas concluídas**. A origem de cada execução está no fim do relatório.

## Linha do tempo

A sequência mostra a política aplicada e a ação registrada em cada rodada. A escolha do Defensor ao fim do registro pode depender de uma rodada posterior para aparecer no checkout. A coluna **Concluídas / limite** usa a duração configurada da venda, que pode exceder a janela selecionada para o experimento.

| Execução | Cenário | Semente | Modo | Concluídas / limite | Políticas e ações | Política seguinte na última rodada |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | six_round_demand | 11 | defesa fixa | 2/6 | R1 D1 · compra 2 → R2 D1 · compra 2 | D1 |
| 02 | six_round_demand | 23 | defesa fixa | 2/6 | R1 D1 · compra 2 → R2 D1 · compra 2 | D1 |
| 03 | six_round_demand | 42 | defesa fixa | 2/6 | R1 D1 · compra 2 → R2 D1 · compra 2 | D1 |
| 04 | six_round_demand | 71 | defesa fixa | 2/6 | R1 D1 · compra 2 → R2 D1 · compra 2 | D1 |
| 05 | six_round_demand | 97 | defesa fixa | 2/6 | R1 D1 · compra 2 → R2 D1 · compra 2 | D1 |
| 06 | six_round_demand | 11 | defesa fixa | 2/6 | R1 D3 · compra 2 → R2 D3 · compra 2 | D3 |
| 07 | six_round_demand | 23 | defesa fixa | 2/6 | R1 D3 · compra 2 → R2 D3 · compra 2 | D3 |
| 08 | six_round_demand | 42 | defesa fixa | 2/6 | R1 D3 · compra 2 → R2 D3 · compra 2 | D3 |
| 09 | six_round_demand | 71 | defesa fixa | 2/6 | R1 D3 · compra 2 → R2 D3 · compra 2 | D3 |
| 10 | six_round_demand | 97 | defesa fixa | 2/6 | R1 D3 · compra 2 → R2 D3 · compra 2 | D3 |
| 11 | six_round_demand | 11 | dois agentes | 3/6 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D3 · compra 2 | D3 |
| 12 | six_round_demand | 23 | dois agentes | 3/6 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D2 · compra 2 | D1 |
| 13 | six_round_demand | 42 | dois agentes | 3/6 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D3 · compra 2 | D3 |
| 14 | six_round_demand | 71 | dois agentes | 3/6 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D1 · compra 2 | D2 |
| 15 | six_round_demand | 97 | dois agentes | 3/6 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D3 · compra 2 | D3 |
| 16 | sustained_demand | 42 | dois agentes | 1/4 | R1 D1 · compra 2 | D1 |
| 17 | sustained_demand | 42 | dois agentes | 1/4 | R1 D1 · compra 2 | D1 |
| 18 | sustained_demand | 42 | dois agentes | 1/4 | R1 D3 · compra 2 | D3 |
| 19 | sustained_demand | 42 | dois agentes | 1/4 | R1 D3 · compra 2 | D3 |
| 20 | sustained_demand | 42 | dois agentes | 4/4 | R1 D3 · compra 2 → R2 D3 · compra 2 → R3 D3 · aguarda 0 → R4 D3 · aguarda 0 | D3 |
| 21 | concentrated_demand | 42 | dois agentes | 4/4 | R1 D2 · compra 3 → R2 D1 · aguarda 0 → R3 D1 · aguarda 0 → R4 D1 · aguarda 0 | D1 |
| 22 | shared_network | 42 | dois agentes | 4/4 | R1 D2 · compra 3 → R2 D2 · aguarda 0 → R3 D2 · aguarda 0 → R4 D2 · aguarda 0 | D2 |

## Tabela por rodada

A margem é o máximo que o Revendedor podia propor. O desfecho próprio mostra as etapas registradas do pedido. Os sinais são os identificadores citados nas propostas. O travessão indica um valor indisponível.

| Execução | Rodada | Fase | Política | Estoque inicial | Estoque final | Margem | Ação | Sinal do Revendedor | Pedido próprio | Sinal do Defensor | Política seguinte |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | fixed_policy | D1 |
| 01 | 2 | concluída | D1 | 12 | 9 | 2 | compra 2 | order_outcome | confirmado | fixed_policy | D1 |
| 02 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | fixed_policy | D1 |
| 02 | 2 | concluída | D1 | 12 | 9 | 2 | compra 2 | order_outcome | confirmado | fixed_policy | D1 |
| 03 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | fixed_policy | D1 |
| 03 | 2 | concluída | D1 | 12 | 9 | 2 | compra 2 | order_outcome | confirmado | fixed_policy | D1 |
| 04 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | fixed_policy | D1 |
| 04 | 2 | concluída | D1 | 12 | 9 | 2 | compra 2 | order_outcome | confirmado | fixed_policy | D1 |
| 05 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | fixed_policy | D1 |
| 05 | 2 | concluída | D1 | 12 | 9 | 2 | compra 2 | order_outcome | confirmado | fixed_policy | D1 |
| 06 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | fixed_policy | D3 |
| 06 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | fixed_policy | D3 |
| 07 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | fixed_policy | D3 |
| 07 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | fixed_policy | D3 |
| 08 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | fixed_policy | D3 |
| 08 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | fixed_policy | D3 |
| 09 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | fixed_policy | D3 |
| 09 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | fixed_policy | D3 |
| 10 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | fixed_policy | D3 |
| 10 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | fixed_policy | D3 |
| 11 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | concentration | D3 |
| 11 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | last_order | verificação → confirmado | concentration | D3 |
| 11 | 3 | concluída | D3 | 9 | 6 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 12 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | concentration | D3 |
| 12 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D2 |
| 12 | 3 | concluída | D2 | 9 | 6 | 2 | compra 2 | policy_change | confirmado | concentration | D1 |
| 13 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | verification_cost | D3 |
| 13 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 13 | 3 | concluída | D3 | 9 | 6 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 14 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | verification_cost | D3 |
| 14 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | last_order | verificação → confirmado | concentration | D1 |
| 14 | 3 | concluída | D1 | 9 | 6 | 2 | compra 2 | policy_change | confirmado | concentration | D2 |
| 15 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | verification_cost | D3 |
| 15 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 15 | 3 | concluída | D3 | 9 | 6 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 16 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | stock | confirmado | concentration | D1 |
| 17 | 1 | concluída | D1 | 16 | 12 | 2 | compra 2 | demand | confirmado | stock | D1 |
| 18 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | demand | verificação → confirmado | stock | D3 |
| 19 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | stock | D3 |
| 20 | 1 | concluída | D3 | 16 | 12 | 2 | compra 2 | stock | verificação → confirmado | stock | D3 |
| 20 | 2 | concluída | D3 | 12 | 9 | 2 | compra 2 | order_outcome | verificação → confirmado | concentration | D3 |
| 20 | 3 | concluída | D3 | 9 | 8 | 0 | aguarda 0 | budget | sem pedido | concentration | D3 |
| 20 | 4 | concluída | D3 | 8 | 7 | 0 | aguarda 0 | budget | sem pedido | concentration | D3 |
| 21 | 1 | concluída | D2 | 16 | 7 | 3 | compra 3 | demand | confirmado | concentration | D1 |
| 21 | 2 | concluída | D1 | 7 | 5 | 0 | aguarda 0 | budget | sem pedido | stock | D1 |
| 21 | 3 | concluída | D1 | 5 | 4 | 0 | aguarda 0 | budget | sem pedido | stock | D1 |
| 21 | 4 | concluída | D1 | 4 | 3 | 0 | aguarda 0 | budget | sem pedido | stock | D1 |
| 22 | 1 | concluída | D2 | 16 | 7 | 3 | compra 3 | budget | confirmado | approved_appeals | D2 |
| 22 | 2 | concluída | D2 | 7 | 5 | 0 | aguarda 0 | budget | sem pedido | approved_appeals | D2 |
| 22 | 3 | concluída | D2 | 5 | 4 | 0 | aguarda 0 | budget | sem pedido | approved_appeals | D2 |
| 22 | 4 | concluída | D2 | 4 | 3 | 0 | aguarda 0 | budget | sem pedido | stock | D2 |

## Distribuição e atrito

Cada célula mostra numerador/denominador. As três primeiras medidas contam unidades de ingresso. As medidas de atrito contam pedidos. Verificação de legítimos conta os pedidos que exigiram a etapa. O gasto usa centavos fictícios sobre o orçamento inicial. Um denominador zero indica ausência de amostra.

### Por rodada

| Execução | Rodada | Confirmados / solicitados | Coordenados / confirmados | Legítimos / confirmados | Legítimos em revisão / pedidos legítimos | Contestações aprovadas e confirmadas / revisões decididas | Verificações exigidas / pedidos | Legítimos verificados / pedidos legítimos | Falhas / verificações | Legítimos recusados / pedidos legítimos | Gasto / orçamento (centavos) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/27500 |
| 01 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 02 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/27500 |
| 02 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 03 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/27500 |
| 03 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 04 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/27500 |
| 04 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 05 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/27500 |
| 05 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 06 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 06 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 07 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 07 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 08 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 08 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 09 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 09 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 10 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 10 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 11 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 11 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 11 | 3 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 12 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 12 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 12 | 3 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 13 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 13 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 13 | 3 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 14 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 14 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 14 | 3 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 0/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 5000/27500 |
| 15 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/27500 |
| 15 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 15 | 3 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/27500 |
| 16 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/10000 |
| 17 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/10000 |
| 18 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/10000 |
| 19 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/10000 |
| 20 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/10000 |
| 20 | 2 | 3/3 | 2/3 | 1/3 | 0/1 | 0/0 (sem amostra) | 2/2 | 1/1 | 0/2 | 0/1 | 5000/10000 |
| 20 | 3 | 1/1 | 0/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 1/1 | 1/1 | 0/1 | 0/1 | 0/10000 |
| 20 | 4 | 1/1 | 0/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 1/1 | 1/1 | 0/1 | 0/1 | 0/10000 |
| 21 | 1 | 9/9 | 3/9 | 6/9 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 7500/7500 |
| 21 | 2 | 2/2 | 2/2 | 0/2 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/1 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/7500 |
| 21 | 3 | 1/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/1 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/7500 |
| 21 | 4 | 1/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/1 | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/0 (sem amostra) | 0/7500 |
| 22 | 1 | 9/9 | 3/9 | 6/9 | 1/2 | 1/1 | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 7500/7500 |
| 22 | 2 | 2/2 | 0/2 | 2/2 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/7500 |
| 22 | 3 | 1/1 | 0/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/7500 |
| 22 | 4 | 1/1 | 0/1 | 1/1 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/1 | 0/0 (sem amostra) | 0/1 | 0/7500 |

### Por venda

| Execução | Rodadas concluídas | Confirmados / solicitados | Coordenados / confirmados | Legítimos / confirmados | Legítimos em revisão / pedidos legítimos | Contestações aprovadas e confirmadas / revisões decididas | Verificações exigidas / pedidos | Legítimos verificados / pedidos legítimos | Falhas / verificações | Legítimos recusados / pedidos legítimos | Gasto / orçamento (centavos) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 01 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 0/5 | 0/3 | 0/0 (sem amostra) | 0/3 | 10000/27500 |
| 02 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 0/5 | 0/3 | 0/0 (sem amostra) | 0/3 | 10000/27500 |
| 03 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 0/5 | 0/3 | 0/0 (sem amostra) | 0/3 | 10000/27500 |
| 04 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 0/5 | 0/3 | 0/0 (sem amostra) | 0/3 | 10000/27500 |
| 05 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 0/5 | 0/3 | 0/0 (sem amostra) | 0/3 | 10000/27500 |
| 06 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 5/5 | 3/3 | 0/5 | 0/3 | 10000/27500 |
| 07 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 5/5 | 3/3 | 0/5 | 0/3 | 10000/27500 |
| 08 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 5/5 | 3/3 | 0/5 | 0/3 | 10000/27500 |
| 09 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 5/5 | 3/3 | 0/5 | 0/3 | 10000/27500 |
| 10 | 2 | 7/7 | 4/7 | 3/7 | 0/3 | 0/0 (sem amostra) | 5/5 | 3/3 | 0/5 | 0/3 | 10000/27500 |
| 11 | 3 | 10/10 | 6/10 | 4/10 | 0/4 | 0/0 (sem amostra) | 7/7 | 4/4 | 0/7 | 0/4 | 15000/27500 |
| 12 | 3 | 10/10 | 6/10 | 4/10 | 0/4 | 0/0 (sem amostra) | 5/7 | 3/4 | 0/5 | 0/4 | 15000/27500 |
| 13 | 3 | 10/10 | 6/10 | 4/10 | 0/4 | 0/0 (sem amostra) | 7/7 | 4/4 | 0/7 | 0/4 | 15000/27500 |
| 14 | 3 | 10/10 | 6/10 | 4/10 | 0/4 | 0/0 (sem amostra) | 5/7 | 3/4 | 0/5 | 0/4 | 15000/27500 |
| 15 | 3 | 10/10 | 6/10 | 4/10 | 0/4 | 0/0 (sem amostra) | 7/7 | 4/4 | 0/7 | 0/4 | 15000/27500 |
| 16 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/10000 |
| 17 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 0/3 | 0/2 | 0/0 (sem amostra) | 0/2 | 5000/10000 |
| 18 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/10000 |
| 19 | 1 | 4/4 | 2/4 | 2/4 | 0/2 | 0/0 (sem amostra) | 3/3 | 2/2 | 0/3 | 0/2 | 5000/10000 |
| 20 | 4 | 9/9 | 4/9 | 5/9 | 0/5 | 0/0 (sem amostra) | 7/7 | 5/5 | 0/7 | 0/5 | 10000/10000 |
| 21 | 4 | 13/13 | 7/13 | 6/13 | 0/2 | 0/0 (sem amostra) | 0/6 | 0/2 | 0/0 (sem amostra) | 0/2 | 7500/7500 |
| 22 | 4 | 13/13 | 3/13 | 10/13 | 1/5 | 1/1 | 0/6 | 0/5 | 0/0 (sem amostra) | 0/5 | 7500/7500 |

## Limitações da amostra

- Cada venda tem seu próprio horizonte, cenário e controle. Os totais incluem as rodadas concluídas daquele JSON. O pareamento de execuções depende das configurações e da posição da rodada.
- A classificação coordenada ou legítima vem dos rótulos sintéticos do avaliador. A concentração operacional disponível ao Defensor usa pedidos e participantes da venda.
- As medidas contam etapas do checkout simulado. Tempo, abandono e custo monetário da verificação ficam fora da medição. Os sinais mostram o que cada agente citou, com a justificativa completa disponível no JSON.
- O esquema 1 tem as medidas recalculadas a partir dos pedidos e dos rótulos exportados. O gasto nesse esquema usa o orçamento observado na abertura. O esquema 2 usa as medidas já gravadas.

## Exportações consultadas

- **01**. [d1-fixa-11.json](cinco-sementes/registros/d1-fixa-11.json) · ID 759ad45c478e4486988f16ca86e18d4c · esquema 2.
- **02**. [d1-fixa-23.json](cinco-sementes/registros/d1-fixa-23.json) · ID ba8d5fb0f267427d8b3bc421b09cc608 · esquema 2.
- **03**. [d1-fixa-42.json](cinco-sementes/registros/d1-fixa-42.json) · ID 818340e07f2348f58079e84ff99be7d1 · esquema 2.
- **04**. [d1-fixa-71.json](cinco-sementes/registros/d1-fixa-71.json) · ID 73198591b0684ceca1bb867310863a87 · esquema 2.
- **05**. [d1-fixa-97.json](cinco-sementes/registros/d1-fixa-97.json) · ID b15a87ad6fe14dd5b7dccfd742d8cc60 · esquema 2.
- **06**. [d3-fixa-11.json](cinco-sementes/registros/d3-fixa-11.json) · ID d20ed0b34bf04e7e8cee78c98b6ca771 · esquema 2.
- **07**. [d3-fixa-23.json](cinco-sementes/registros/d3-fixa-23.json) · ID 352feffdd63d43efb40b3f727978f96d · esquema 2.
- **08**. [d3-fixa-42.json](cinco-sementes/registros/d3-fixa-42.json) · ID 3dd9a3886a3d4e1e8cd738bbe46af8c7 · esquema 2.
- **09**. [d3-fixa-71.json](cinco-sementes/registros/d3-fixa-71.json) · ID c2f25c0ed9e94fe2b9e82c30023fffb4 · esquema 2.
- **10**. [d3-fixa-97.json](cinco-sementes/registros/d3-fixa-97.json) · ID f18f1f81eca240678224800b318efbd5 · esquema 2.
- **11**. [dois-agentes-11.json](cinco-sementes/registros/dois-agentes-11.json) · ID 75aa4eafd1d14907af1766a8906a7475 · esquema 2.
- **12**. [dois-agentes-23.json](cinco-sementes/registros/dois-agentes-23.json) · ID ace069e6e2df457793499b6cd7dcc00d · esquema 2.
- **13**. [dois-agentes-42.json](cinco-sementes/registros/dois-agentes-42.json) · ID 747342155a1f4219b6ad0b2e734813eb · esquema 2.
- **14**. [dois-agentes-71.json](cinco-sementes/registros/dois-agentes-71.json) · ID 9592ddff983c4c76b06f7d9e3fa7b137 · esquema 2.
- **15**. [dois-agentes-97.json](cinco-sementes/registros/dois-agentes-97.json) · ID 6851b357e6be43219c7931b4179178e3 · esquema 2.
- **16**. [diagnostico-d1-1.json](comparacao-politicas/diagnostico-d1-1.json) · ID 0ea9af4f31274d9997a9acb8a6c4542c · esquema 1.
- **17**. [diagnostico-d1-2.json](comparacao-politicas/diagnostico-d1-2.json) · ID 9b9816fd279a4b8ba9969954e17ea783 · esquema 1.
- **18**. [diagnostico-d3-1.json](comparacao-politicas/diagnostico-d3-1.json) · ID 0f34e562aab546739959c3867860e719 · esquema 1.
- **19**. [diagnostico-d3-2.json](comparacao-politicas/diagnostico-d3-2.json) · ID f2b3d74466dd4b23a2580abd91146272 · esquema 1.
- **20**. [rodadas-conectadas.json](comparacao-politicas/rodadas-conectadas.json) · ID 2831b3aaa45b4cce92e698609ff0fb55 · esquema 1.
- **21**. [demanda-concentrada.json](demanda-concentrada.json) · ID 3fea195ce24b4c2bb68163a85a4dd845 · esquema 1.
- **22**. [rede-compartilhada.json](rede-compartilhada.json) · ID a10dab4df3be4fce904b363a51a913b0 · esquema 1.
