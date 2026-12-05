# Comparação de políticas com margem de compra

[📖 README](../../../README.md) · [📘 Trabalho 1 — Relatório completo](../../trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](../../trabalho-2.md) · **[⚖️ Comparação de políticas](README.md)**

As execuções usam **Demanda em várias rodadas** com o mesmo evento fictício, semente 42 e estoque de 16 ingressos a R$ 25,00. A cota é de quatro. O Revendedor tem demanda total de quatro ingressos, orçamento de R$ 100,00 e limite de duas unidades por proposta. Cada comprador de fundo solicita uma unidade. As execuções foram realizadas na revisão `81810a5`, com Agno e o modelo `openai/gpt-oss-120b` via Groq.

## Protocolo

- **Diagnóstico de abertura.** Foram planejados dois pares de execuções, cada um com uma abertura em D1 e outra em D3. A comparação usa a primeira proposta do Revendedor, feita antes da decisão do Defensor. Cada abertura começa com orçamento de R$ 100,00, estoque de 16 e margem de duas unidades. A semente e o limite de quatro rodadas por venda dão a mesma distribuição de chegadas de fundo.
- **Rodadas conectadas.** Uma venda separada começa em D3. Em cada rodada, o Revendedor observa e propõe, o checkout processa os pedidos e o Defensor escolhe a política seguinte. A comparação registra a política efetivamente aplicada, a margem de compra, o sinal, a ação, a quantidade e o desfecho do pedido próprio.

A margem é o valor registrado em `buyer.max_purchase_quantity` antes do checkout. A comparação de escolhas usa as rodadas com margem positiva. As rodadas sem margem permanecem no histórico para mostrar a evolução da venda.

## Diagnóstico de abertura

| Registro | Política | Margem | Sinal do Revendedor | Ação | Quantidade | Desfecho do pedido próprio |
| --- | --- | ---: | --- | --- | ---: | --- |
| [Par 1 · D1](diagnostico-d1-1.json) | D1 | 2 | `stock` | Comprar | 2 | Confirmado na entrada do checkout |
| [Par 1 · D3](diagnostico-d3-1.json) | D3 | 2 | `demand` | Comprar | 2 | Aguardou verificação de titular e foi confirmado |
| [Par 2 · D1](diagnostico-d1-2.json) | D1 | 2 | `demand` | Comprar | 2 | Confirmado na entrada do checkout |
| [Par 2 · D3](diagnostico-d3-2.json) | D3 | 2 | `stock` | Comprar | 2 | Aguardou verificação de titular e foi confirmado |

Os dois pares coincidiram na ação e na quantidade. Os sinais `stock` e `demand` apareceram sob as duas políticas. Cada abertura confirmou dois ingressos para o Revendedor e dois para os compradores de fundo. D3 acrescentou verificação de titular aos três pedidos e todos terminaram confirmados. A revisão por rede estava ativa sob D3. Nenhum pedido entrou em revisão nestas aberturas.

## Venda com rodadas conectadas

A venda `2831b3aaa45b4cce92e698609ff0fb55` completou quatro rodadas. As decisões pendentes foram retomadas no mesmo ID após interrupções do provedor. [Registro completo](rodadas-conectadas.json)

| Rodada | Política | Estoque antes → depois | Margem | Sinal do Revendedor | Ação e quantidade | Desfecho do pedido próprio | Proposta do Defensor |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| 1 | D3 | 16 → 12 | 2 | `stock` | Comprar 2 | Verificação → confirmado | Manter D3 · `stock` |
| 2 | D3 | 12 → 9 | 2 | `order_outcome` | Comprar 2 | Verificação → confirmado | Manter D3 · `concentration` |
| 3 | D3 | 9 → 8 | 0 | `budget` | Aguardar · 0 | Sem pedido próprio | Manter D3 · `concentration` |
| 4 | D3 | 8 → 7 | 0 | `budget` | Aguardar · 0 | Sem pedido próprio | Manter D3 · `concentration` |

Na rodada 2, o Revendedor tinha R$ 50,00 e citou a confirmação do pedido `cee1fa47` da rodada 1. O próprio pedido aparecia na observação como confirmado após verificação. O Defensor manteve D3 ao observar quatro de sete ingressos com o maior comprador. Nas rodadas 3 e 4, o Revendedor já tinha adquirido toda a sua demanda de quatro unidades e aguardou citando orçamento zero. A venda emitiu nove ingressos, quatro para o Revendedor e cinco para os compradores de fundo.

## Como repetir

Carregue os exemplos na bilheteria e use o ID de **Festival de Rua · Demo D2** retornado por `list-events`. Para cada par, inicie uma execução por política com a chave Groq configurada. O nome do evento vem do catálogo e a opção `--policy` define a regra da venda isolada.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO_D2'
foreach ($politica in @('D1', 'D3', 'D1', 'D3')) {
    uv run python src/main.py start --event $evento --scenario sustained_demand --policy $politica --seed 42 --stock 16 --rounds 4 --steps 1
}
```

Para rodar a venda conectada, crie um novo ID com a mesma configuração e D3 inicial. Avance a execução com `uv run python src/main.py resume ID_DA_EXECUCAO`. Se uma decisão ficar pendente, use o mesmo ID para retomar. Os JSONs de referência associam `rounds[].buyer.decision` ao pedido de papel `buyer` em `rounds[].purchases`.
