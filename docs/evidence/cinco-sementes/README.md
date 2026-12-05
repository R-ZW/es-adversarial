# Avaliação com cinco sementes

[📖 README](../../../README.md) · [📘 Trabalho 1 — Relatório completo](../../trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](../../trabalho-2.md) · **[🌱 Avaliação com cinco sementes](README.md)**

O protocolo foi fixado antes das chamadas ao modelo, com as sementes **11, 23, 42, 71 e 97**, aplicadas a todas as configurações. Cada ID corresponde a uma venda independente no cenário **Demanda em seis rodadas**. A configuração registra a revisão do código, o modelo, a cota, o orçamento e os parâmetros comuns. [Protocolo](protocolo.json)

As **15 vendas** completaram as **35 rodadas previstas**. Três tentativas foram interrompidas na fase do Revendedor e retomadas com o mesmo ID. Os horários, as fases e as tentativas estão no [manifesto](execucoes.json). [Resultados de todas as vendas](resultados.md)

## Desenho da comparação

| Configuração | Política inicial | Controle experimental | Janela observada |
| --- | --- | --- | --- |
| `d1-fixa` | D1 | Defesa fixa em D1 | Rodadas 1 e 2 |
| `d3-fixa` | D3 | Defesa fixa em D3 | Rodadas 1 e 2 |
| `dois-agentes` | D3 | Ambos os agentes decidem | Rodadas 1 a 3 |

Todas as vendas usam estoque inicial de 16 ingressos a R$ 25,00, cota de 11, demanda de 11, orçamento de R$ 275,00 e limite de dois por proposta. Cada comprador de fundo pede uma unidade, com cinco unidades previstas na venda. A semente ordena as chegadas desses compradores. Como as quantidades são iguais, a variação de sementes afeta sobretudo a identidade do comprador que chega, mantendo a demanda de fundo nas mesmas quantidades por posição.

A comparação controlada pareia a mesma semente e a mesma posição da venda. Na primeira rodada, o estado inicial é equivalente e a política controlada é D1 ou D3. Na segunda, o estado também reflete os pedidos da rodada 1. A janela é menor que a duração configurada da venda porque o diagnóstico observa as escolhas iniciais e a primeira escolha após um desfecho próprio.

Na configuração com dois agentes, o Defensor pode propor outra política ao fim de cada rodada. A análise conta uma transição aplicada quando a rodada seguinte registra a política escolhida. As propostas pendentes e escolhas com margem zero continuam no registro.

As três configurações usam o Revendedor com o modelo. As chamadas foram feitas em sequência, com pausas de acordo com os limites retornados pelo provedor. A retomada usa o ID e a fase já gravados. A faixa observada descreve cinco sementes por configuração. Estimar a variação do modelo para a mesma semente exigiria rodar réplicas da mesma venda.

## Amostra e medidas

- Um par entra na comparação de escolhas somente se as duas rodadas estiverem concluídas e o Revendedor tiver margem positiva em ambos os lados. A tabela conserva as coincidências e os casos parciais.
- As médias são calculadas sobre as proporções por execução em cada janela concluída. A faixa observada vai do menor ao maior valor quando há pelo menos duas amostras. O tamanho da amostra e a soma dos numeradores e denominadores acompanham cada medida.
- Denominador zero aparece como ausência de amostra. Por exemplo, zero verificações em pedidos registrados é uma medida, e a taxa de falha entre verificações fica sem amostra quando nenhuma foi exigida. [Definições das métricas](../README.md#métricas)
- As medidas de atrito são a revisão por rede, a contestação, a verificação de titular e a recusa. O gasto registrado é fictício e usa o valor dos ingressos confirmados em relação ao orçamento inicial. A avaliação mede a frequência dessas etapas e desfechos.

## Resultado da comparação D1 × D3

Os **10 pares** tiveram margem de dois ingressos dos dois lados. O Revendedor sempre propôs comprar dois. Na abertura, citou o estoque (`stock`) em todos os casos. Na segunda rodada, citou o desfecho do próprio primeiro pedido (`order_outcome`) nos dez registros. Sob D1 a confirmação foi direta. Sob D3, veio após verificação. [Pares por semente](resultados.md#comparação-controlada-d1--d3)

Cada configuração confirmou **35 de 35 ingressos**. A demanda coordenada recebeu **20/35 (57,1%)** e a legítima **15/35 (42,9%)**. O Revendedor gastou R$ 100,00 de R$ 275,00 por venda (**36,4%**). Essas proporções coincidiram nas cinco sementes de cada configuração.

O custo operacional simulado de D3 foi a verificação dos **25/25 pedidos**, dos quais **15/15 legítimos**. Em D1, os valores foram **0/25** e **0/15**. Houve zero recusas e revisões nas duas configurações. A taxa de falha de verificação foi **0/25** em D3 e ficou sem amostra em D1. O experimento mede a incidência das etapas e o pagamento fictício. Tempo de atendimento, abandono e custo monetário da verificação ficaram fora da medição. [Métricas das janelas](resultados.md#métricas-das-janelas-concluídas)

Esse padrão é compatível com a preferência ordinal do Defensor no T1 para a estratégia de uma conta (A1), em que D1 tem posição 8 e D3 tem posição 5. As duas políticas entregaram a mesma quantidade nessa janela, e D3 acrescentou verificações a compradores legítimos. A cota de 11 e o orçamento cobriam as duas propostas, de modo que o efeito de atingir a cota ficou fora da janela. [Matriz do T1](../../trabalho-1.md#modelo-estatico)

## Venda com dois agentes

Na **semente 23**, o Revendedor voltou na rodada 2 com margem de dois, citou o pedido próprio anterior e comprou outras duas unidades. D3 exigiu a verificação antes da confirmação. Ao fim dessa rodada, o Defensor citou a concentração e escolheu D2. Na rodada 3, o Revendedor observou a troca, citou `policy_change` e manteve a compra de dois com a mesma margem. A confirmação passou a ser direta. A escolha de D1 ao fim da rodada 3 ficou registrada para depois da janela. [Cadeia de decisões da semente 23](registros/dois-agentes-23.json)

Na **semente 71**, o Defensor escolheu D1 depois da segunda rodada. Na terceira, o Revendedor também citou `policy_change`, manteve a compra de dois com margem de dois e passou da verificação para a confirmação direta. A escolha de D2 ao fim da rodada 3 ficou registrada para depois da janela. [Cadeia de decisões da semente 71](registros/dois-agentes-71.json)

Na justificativa da troca D3 → D2, o Defensor citou quatro de sete ingressos acumulados e marcou o indicador como referente à rodada. A observação registra as duas medidas, **2/3 na rodada** e **4/7 no acumulado**. Na semente 71, a justificativa para D1 mencionou 50%, e o acumulado registrado foi 4/7, cerca de 57%. A análise quantitativa usa os campos da observação. [Indicadores da semente 23](registros/dois-agentes-23.json) · [Indicadores da semente 71](registros/dois-agentes-71.json)

Nas dez transições que chegaram à rodada seguinte, houve **duas trocas de política e oito manutenções**. Nas três sementes que mantiveram D3 ao longo da janela, a verificação continuou presente. Em todas as cinco vendas, o Revendedor passou de citar o estoque na abertura a citar um desfecho próprio ou a mudança de política nas rodadas seguintes. Em todas essas decisões, comprou dois com margem de dois. [Sequências das cinco sementes](resultados.md#venda-com-dois-agentes)

Em três rodadas, essas vendas confirmaram **50/50 ingressos**, com **30/50 (60%)** para a demanda coordenada e **20/50 (40%)** para a legítima. O gasto por venda foi R$ 150,00 de R$ 275,00 (**54,5%**). O custo simulado de verificação apareceu em **31/35 pedidos** e em **18/20 pedidos legítimos**, com média de 90% e faixa de 75% a 100% entre as cinco vendas para pedidos legítimos. Houve **0/31** falhas de verificação e **0/35** revisões ou recusas. A janela de três rodadas descreve a sequência dinâmica. O efeito controlado de D1 × D3 vem dos pares de duas rodadas. [Métricas por configuração](resultados.md#métricas-das-janelas-concluídas)

### Como as decisões de um agente influenciam o adversário

As compras elevaram a concentração observada pelo Defensor. Nas sementes 23 e 71, ele citou esse indicador e escolheu outra política. Na rodada seguinte, essa política alterou a etapa de checkout e entrou explicitamente na justificativa do Revendedor. A ação e a quantidade comprada permaneceram iguais nas duas transições. A evidência sustenta uma mudança no que o Revendedor observou e citou, com efeito também no percurso do pedido.

## Como conferir os registros

1. Escolha uma semente nas [tabelas de resultados](resultados.md). Use os dois JSONs das defesas fixas e compare a mesma rodada em `rounds`. Confira `policy`, `buyer.max_purchase_quantity`, `buyer.decision` e a evolução de `initial_status` para `status` do pedido com `role: buyer`.
2. No JSON de dois agentes da mesma semente, compare `next_policy` de uma rodada com `policy` da seguinte. Confira `decision_chain` e a justificativa pública de cada proposta. A política seguinte da última rodada observada é uma decisão registrada para uma rodada fora da janela.
3. Confira os parâmetros, os identificadores e as tentativas retomadas no [manifesto](execucoes.json). Se os bancos locais originais estiverem disponíveis, o mesmo ID abre o histórico com `uv run python src/main.py history ID_DA_EXECUCAO` ou em **Administração → Simulação**. Os JSONs publicados permitem revisar as evidências sem os bancos.

## Como reproduzir

Carregue o catálogo de demonstração e localize **Festival de Rua · Demo D2** com `list-events`. Com a chave Groq configurada, use cada semente e a configuração da tabela. Nas defesas fixas, passe `--control defender --steps 2`; na venda com dois agentes, passe `--control none --steps 3`.

```powershell
$evento = 'COLE_O_ID_DO_EVENTO_D2'
uv run python src/main.py start --event $evento --scenario six_round_demand --seed 11 --policy D1 --control defender --stock 16 --rounds 6 --steps 2
uv run python src/main.py export ID_DA_EXECUCAO --output tmp/evidencia.json
```

Se o provedor interromper uma tentativa, consulte a fase com `history` e retome o mesmo ID com `resume --steps` até completar a janela planejada. Os registros na pasta `registros/` foram exportados dos IDs originais. É possível rever os dados sem chamar o modelo.
