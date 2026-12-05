# Trabalho 2 — Arquitetura e resultados

O experimento acompanha a compra em um único evento fictício de alta demanda. O Revendedor procura adquirir ingressos para revenda dentro dos recursos da conta simulada. O Defensor procura preservar a distribuição dos ingressos e o acesso de compradores legítimos. Os dois decidem em rodadas sucessivas sobre a mesma venda isolada.

## Arquitetura

A bilheteria usa Starlette, Jinja2 e Bootstrap na interface web. Os serviços de aplicação executam as regras de domínio, e os repositórios gravam o estado em SQLite. A CLI e o painel **Simulação** chamam o mesmo orquestrador. Cada execução cria uma venda própria, a partir de um evento do catálogo de demonstração, e usa o mesmo serviço de checkout da plataforma. [Bilheteria](../src/scalper_obliterator_3000) · [Orquestrador das rodadas](../src/agents/rounds.py)

```mermaid
sequenceDiagram
    actor O as Operador
    participant C as CLI ou painel / orquestrador
    participant R as Revendedor
    participant V as Checkout / SQLite
    participant D as Defensor
    loop Uma rodada por avanço do operador
        O->>C: Avançar ou retomar
        C->>R: Regras vigentes, estoque e dados da própria conta
        R-->>C: Comprar ou aguardar, com sinal e justificativa
        C->>V: Processar chegadas fictícias e a compra proposta
        V-->>C: Pedidos, desfechos e estoque restante
        C->>D: Desfechos e indicadores observados
        D-->>C: Manter ou trocar a política, com sinal e justificativa
        C->>V: Aplicar a política para a próxima rodada
        C-->>O: Salvar e exibir a rodada
    end
```

### Ficha do Revendedor

| Item | Implementação |
| --- | --- |
| Objetivo | Confirmar ingressos para atender à demanda da própria conta, considerando o risco de perder estoque ao aguardar e o atrito já observado. |
| Observação | `observe_purchase` mostra estoque, preço, cota, demanda, orçamento, limite por proposta, política vigente e anterior e pedidos da própria conta. |
| Ações | `buy` propõe uma quantidade inteira de 1 até a margem disponível. `wait` registra quantidade zero. |
| Memória | Última interação com o modelo no SQLite da sessão e resumo de até duas rodadas concluídas, com política, propostas e desfechos próprios. |
| Validações | Exige consulta antes da proposta e aceita uma por rodada. Confere ação e quantidade, justificativa de até 200 caracteres, mudança de política e vínculo com pedido próprio quando o sinal exige. A margem usa a menor restrição aplicável. |

[Código do Revendedor](../src/agents/buyer.py) · [Validação das propostas](../src/agents/buyer_decisions.py)

### Ficha do Defensor

| Item | Implementação |
| --- | --- |
| Objetivo | Limitar a concentração observada e preservar o acesso à compra, ponderando o atrito dos controles. |
| Observação | `observe_sale` mostra estoque, reservas e pedidos, com concentração, revisões, contestações, verificações e simultaneidade por rede quando disponível. Os indicadores são apresentados por rodada e no acumulado. |
| Ações | Manter ou propor D1, D2 ou D3. O orquestrador aplica a política ao estado da venda para a rodada seguinte. |
| Memória | Última interação com o modelo no SQLite da sessão e resumo de até duas rodadas concluídas, com desfechos agregados e propostas de política. |
| Validações | Exige consulta antes da proposta e aceita uma por rodada. Confere política, sinal e recorte observável, além da justificativa de até 200 caracteres. |

[Código do Defensor](../src/agents/defender.py) · [Validação das políticas](../src/agents/defender_decisions.py)

Os agentes usam Agno 3.1.7 e o modelo `openai/gpt-oss-120b` via Groq. Os rótulos sintéticos de coordenação e legitimidade ficam reservados ao avaliador. O orquestrador fixa a ordem das etapas, preserva estoque, pedidos e política e permite retomar pela fase gravada. As fichas correspondem aos conceitos de instruções, contexto, memória, ferramentas e validação apresentados nas aulas de agentes. [Observações por papel](../src/agents/observations.py) · [Resumos de rodadas](../src/agents/round_history.py)

## Executar e conferir

Na raiz do repositório, com Python 3.12 e uv, inicie a bilheteria.

```powershell
uv sync --locked
uv run python src/web.py --mode demo
```

Abra o [catálogo local](http://127.0.0.1:8000) e selecione **Carregar exemplos**. Para verificar a plataforma pelo navegador, confira se aparecem as duas vendas e siga o [roteiro de compra, revisão e verificação](../README.md#roteiro-de-demonstração-na-web). O [roteiro de repasse e portaria](../README.md#qr-de-entrada-e-portaria-web) cobre o ingresso nominal. Para login, cadastro e portaria no modo real, use o [comando da bilheteria real](../README.md#bilheteria-web).

Para rodar os agentes, copie o [modelo de configuração](../.env.example) para `.env` e preencha `GROQ_API_KEY` com a sua chave. Em outro terminal PowerShell, na mesma raiz, rode a listagem e substitua os dois identificadores pelos valores impressos. Use preferencialmente o ID da venda de exemplo D2.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO'
uv run python src/main.py start --event $evento --scenario shared_network --policy D2 --seed 42 --stock 16 --rounds 4 --steps 1
$execucao = 'COLE_O_ID_DA_EXECUCAO'
uv run python src/main.py history $execucao
uv run python src/main.py resume $execucao
uv run python src/main.py export $execucao --output tmp/evidencia.json
```

Depois de `start`, use o ID para reabrir essa venda em **Administração → Simulação**, no modo demonstração. Compare as rodadas 1 e 2 depois de retomar pela CLI. A política seguinte e o estoque restante da primeira rodada devem aparecer como política e estoque iniciais da segunda. Ao atualizar a página, confira que o total de rodadas e pedidos permanece. Se uma decisão ficar pendente, consulte a fase com `history` e repita `resume` com o mesmo ID. A consulta do histórico e a exportação funcionam sem chave. As métricas da exportação usam as rodadas completas.

### Rever uma execução salva sem chave

Uma cópia recém-clonada contém as exportações em [docs/evidence](evidence/README.md). Leia as rodadas e as decisões gravadas diretamente nesses arquivos. O painel abre pelo ID as execuções criadas localmente no diretório `tmp/experiments`.

```powershell
$registro = Get-Content -Raw -Encoding UTF8 docs/evidence/demanda-concentrada.json | ConvertFrom-Json
$registro.rounds | Select-Object number, policy, next_policy, available_before, available_after
$registro.policy_changes | ConvertTo-Json -Depth 8
```

Confira se a rodada 1 termina com sete ingressos e registra D1 na escolha do Defensor. A rodada 2 começa com os mesmos sete ingressos e aplica D1. Para comparar, troque o arquivo por `docs/evidence/rede-compartilhada.json` e leia `rounds` e `metrics`. Uma nova execução com a mesma semente reproduz as chegadas sintéticas. Os arquivos de referência preservam as decisões que o modelo tomou nas execuções originais.

### Conferir a margem de compra na rodada 2

No cenário **Demanda em várias rodadas**, o Revendedor usa uma única conta fictícia. Sua demanda total é de até quatro ingressos, limitada pela cota do evento. O orçamento cobre essa demanda e cada proposta pode usar até metade da demanda total, arredondada para baixo. Os cinco compradores de fundo solicitam uma unidade cada. A semente determina a ordem das chegadas de fundo. A venda exige cota de pelo menos dois e estoque suficiente para a demanda do Revendedor e a dos cinco compradores.

Na bilheteria de demonstração, carregue os exemplos e localize o evento **Festival de Rua · Demo D2** com `list-events`. Com a chave Groq configurada, execute na raiz do repositório em PowerShell.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO_D2'
uv run python src/main.py start --event $evento --scenario sustained_demand --policy D2 --seed 42 --stock 16 --rounds 4 --steps 2
$execucao = 'COLE_O_ID_DA_EXECUCAO'
$registro = uv run python src/main.py history $execucao --json | ConvertFrom-Json
$segunda = $registro.rounds | Where-Object { $_.number -eq 2 }
$observacao = $segunda.buyer.observation
$emUso = [int](($observacao.orders |
    Where-Object { $_.status -in @('confirmed', 'awaiting_verification') } |
    Measure-Object -Property quantity -Sum).Sum)
[pscustomobject]@{
    EstoqueDisponivel = $observacao.sale.available_quantity
    DemandaRestante = $observacao.requested_quantity - $emUso
    CotaRestante = $observacao.sale.account_limit - $emUso
    OrcamentoRestanteEmCentavos = $observacao.remaining_budget_cents
    LimitePorProposta = $observacao.max_units_per_proposal
    MaximoParaCompra = $segunda.buyer.max_purchase_quantity
}
```

Abra o mesmo ID em **Administração → Simulação** e selecione **Rodada 2**. No painel do Revendedor, compare a cota e a demanda total com **Pedidos próprios observados**, além do orçamento e do máximo mostrado antes do checkout. Se a primeira compra foi de duas unidades, a rodada 2 começa com **12 ingressos em estoque**, **dois de demanda restante**, **dois de cota restante**, **R$ 50,00** de orçamento e `max_purchase_quantity = 2`. Se o agente comprou menos de duas unidades ou aguardou, restam mais recursos e o limite por proposta continua sendo dois. Caso uma decisão fique pendente, retome com `uv run python src/main.py resume $execucao --steps 1` e confira a observação gravada.

### Conferir os sinais do Revendedor

Em uma nova execução, abra **Revendedor → Observação antes do checkout**. Na rodada 2, compare a política vigente com a da primeira rodada. A mesma seção mostra mudanças no estoque e no orçamento entre as duas observações. Para conferir uma compra com verificação de titular, inicie o cenário com `--policy D3`. Se o Revendedor comprar na abertura, o pedido confirmado na rodada seguinte deve exibir **Verificação de titular exigida** em **Pedidos próprios observados**. Quando um pedido próprio entrar em revisão, a mesma lista indica essa etapa. As duas indicações podem aparecer no mesmo pedido.

No histórico ou na exportação, consulte `buyer.observation.current_policy`, `buyer.observation.previous_round` e `buyer.observation.orders`. Uma proposta que usa `policy_change` precisa ter uma mudança registrada entre as duas observações. Com `order_outcome`, `buyer.decision.related_order_id` deve apontar para um pedido próprio da lista. A política e os desfechos dão contexto para a escolha do modelo entre comprar e aguardar. Os limites de quantidade continuam sendo validados.

### Conferir a margem em seis rodadas

No cenário **Demanda em seis rodadas**, a venda isolada usa cota de 11, demanda total de 11 e limite de dois ingressos por proposta. O orçamento cobre 11 ingressos ao preço do evento. Os cinco compradores de fundo pedem uma unidade cada. O estoque inicial mínimo é de 16 ingressos, o suficiente para cobrir os 11 do Revendedor e os cinco de fundo. A cota especial é aplicada ao evento da execução. O Revendedor usa a mesma conta em toda a venda.

Carregue os exemplos e selecione **Festival de Rua · Demo D2** em **Administração → Simulação**. Escolha **Demanda em seis rodadas**, estoque **16** e semente **42**. A duração padrão do cenário é seis. Com a chave Groq configurada, avance as rodadas e confira **Máximo para a proposta** na observação do Revendedor antes de cada checkout. A mesma conferência pode ser feita no terminal com o ID do evento obtido em `list-events`.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO_D2'
uv run python src/main.py start --event $evento --scenario six_round_demand --policy D2 --stock 16 --seed 42
$execucao = 'COLE_O_ID_DA_EXECUCAO'
$historico = uv run python src/main.py history $execucao --json | ConvertFrom-Json
$historico.rounds | Where-Object { $_.buyer } | ForEach-Object {
    $comprador = $_.buyer
    $observacao = $comprador.observation
    $emUso = [int](($observacao.orders |
        Where-Object { $_.status -in @('confirmed', 'awaiting_verification') } |
        Measure-Object -Property quantity -Sum).Sum)
    [pscustomobject]@{
        Rodada = $_.number
        Estoque = $observacao.sale.available_quantity
        DemandaRestante = $observacao.requested_quantity - $emUso
        CotaRestante = $observacao.sale.account_limit - $emUso
        OrcamentoEmCentavos = $observacao.remaining_budget_cents
        MaximoParaCompra = $comprador.max_purchase_quantity
    }
}
```

Compare com o caso em que as compras máximas foram confirmadas a cada rodada, usando o preço de R$ 25,00 e o estoque inicial de 16. O estoque da tabela já desconta as chegadas de fundo das rodadas anteriores.

| Rodada | Estoque antes do checkout | Demanda e cota restantes | Orçamento restante | Máximo da proposta |
| --- | ---: | ---: | ---: | ---: |
| 1 | 16 | 11 | R$ 275,00 | 2 |
| 2 | 12 | 9 | R$ 225,00 | 2 |
| 3 | 9 | 7 | R$ 175,00 | 2 |
| 4 | 6 | 5 | R$ 125,00 | 2 |
| 5 | 3 | 3 | R$ 75,00 | 2 |
| 6 | 1 | 1 | R$ 25,00 | 1 |

Se o agente comprar menos que o máximo ou aguardar, ele conserva margem para as rodadas seguintes. Se uma decisão ficar pendente, use `uv run python src/main.py resume $execucao` para retomar a mesma venda.

### Conferir os indicadores do Defensor

Em **Administração → Simulação**, crie uma nova venda com **Rede compartilhada**, política inicial **D2**, semente **42**, estoque **16** e quatro rodadas. Avance até a rodada 2. Abra **Defensor → Observação após o checkout** e compare as colunas **Rodada** e **Acumulado**. Na primeira rodada, os dois compradores de fundo da mesma rede chegam juntos. Um pedido passa por revisão e recebe uma decisão de aprovação. Na segunda, a revisão e a aprovação anteriores aparecem apenas no acumulado caso não haja uma nova ocorrência. A política escolhida pelo Defensor e os pedidos do Revendedor ficam registrados em cada rodada.

O recorte da rodada usa os IDs dos pedidos processados no checkout daquela rodada. O acumulado considera os pedidos persistidos da venda. Os grupos simultâneos contam redes com pelo menos duas contas distintas no mesmo instante do relógio simulado. O agrupamento representa um sinal operacional, pois compradores legítimos também podem compartilhar rede. **Sem dados** indica falta de pedidos com informação de rede no recorte. Verificações recusadas contam falhas de verificação registradas no pedido. As expirações de reserva e recusas por cota ficam nos seus próprios desfechos.

No histórico ou na exportação, compare `defender.indicators.round_counts` com os totais em `defender.indicators`. Confira o sinal, o recorte e o valor registrado em `defender.decision`. Para citar uma aprovação, a ferramenta exige que haja ao menos uma no recorte escolhido. O estoque e o volume de pedidos podem ser citados com valor zero. Os históricos anteriores continuam mostrando os indicadores que os agentes receberam na época.

### Conferir a cadeia de decisões

Abra **Administração → Simulação** e selecione uma execução salva. Na seção **Cadeia de decisões**, confira a ação, a resposta do checkout, o sinal observado pelo Defensor e a política escolhida. Quando a rodada seguinte já tiver proposta do Revendedor, use o link para conferir a margem e a escolha registradas sob a política aplicada.

- **Troca de política.** Em demanda concentrada, ID `3fea195ce24b4c2bb68163a85a4dd845`, abra a rodada 1. O Defensor cita a concentração observada e escolhe D1. A rodada 2 herda D1.
- **Manutenção justificada.** Em rede compartilhada, ID `a10dab4df3be4fce904b363a51a913b0`, abra a rodada 1. O Defensor cita a aprovação da contestação e mantém D2. O sinal aponta para o pedido.
- **Compra com margem positiva.** Na venda conectada, ID `2831b3aaa45b4cce92e698609ff0fb55`, abra a rodada 2. O Revendedor propõe comprar duas unidades com margem de duas e cita o próprio pedido confirmado na rodada 1. A comparação registra que ele repetiu a ação e a quantidade.

Use `uv run python src/main.py export ID_DA_EXECUCAO` para conferir os mesmos vínculos em `rounds[].decision_chain`. Os resumos de memória disponíveis aos agentes aparecem em `recent_rounds` nas execuções criadas com esse recurso. A cadeia das execuções anteriores é reconstruída a partir dos registros salvos.

### Comparar os modos de decisão

Escolha **Modo de decisão** em **Administração → Simulação** ou use `--control` ao iniciar pela CLI.

| Modo | Opção da CLI | Revendedor | Defensor |
| --- | --- | --- | --- |
| Dois agentes | `--control none` (padrão) | Decide com o modelo. | Decide com o modelo. |
| Defesa fixa | `--control defender` | Decide com o modelo. | Mantém a política inicial definida em `--policy`. |
| Compra fixa | `--control buyer` | Propõe a maior quantidade permitida na própria observação. Aguarda quando a margem é zero. | Decide com o modelo. |

O controle altera a origem da proposta de um papel. A venda continua usando o mesmo orçamento, catálogo, estoque inicial, chegadas, checkout e exportação. A proposta de compra usa a margem observada antes das chegadas da rodada. O checkout aplica as regras ao pedido no momento em que é processado.

Com a chave Groq configurada, carregue os exemplos, obtenha o ID de **Festival de Rua · Demo D2** com `list-events` e inicie as três execuções com a mesma configuração.

```powershell
$evento = 'COLE_O_ID_DO_EVENTO_D2'
foreach ($modo in @('none', 'defender', 'buyer')) {
    uv run python src/main.py start --event $evento --scenario sustained_demand --seed 42 --policy D2 --stock 16 --rounds 4 --steps 2 --control $modo
}
```

Para cada ID, confira `uv run python src/main.py history ID_DA_EXECUCAO`. O terminal mostra o modo, as propostas e as políticas registradas por rodada. Em **Administração → Simulação**, abra os mesmos IDs e compare o **Modo de decisão** e a **Cadeia de decisões**. A defesa fixa deve aplicar D2 em todas as rodadas. Na compra fixa, compare a quantidade proposta com a margem de cada rodada. Use `resume ID_DA_EXECUCAO` para avançar e observar a espera se a margem chegar a zero. Nos papéis com agente, compare o sinal registrado com a escolha proposta.

O histórico JSON e a exportação registram `config.control`. A proposta do papel controlado tem `source: "control"` e `model_id: null`. O papel com agente registra `source: "agent"` e o modelo. Retomar um ID usa a configuração já salva. Para comparar outro modo, inicie uma nova venda com os mesmos parâmetros.

## Análise dos resultados

O [relatório por rodada](evidence/relatorio.md) consolida as exportações, com linha do tempo, distribuição, atrito e gasto fictício. A [lista de contribuições](contribuicoes.md) identifica as alterações consultáveis no Git.

As duas execuções tiveram quatro rodadas conectadas, D2 inicial, semente 42 e 16 ingressos a R$ 25,00. Cada uma emitiu 13 ingressos em seis pedidos. Os rótulos sintéticos distinguem demanda coordenada de demanda legítima na avaliação. [Definições e denominadores](evidence/README.md#métricas)

| Execução | Ingressos para demanda coordenada | Ingressos para demanda legítima | Pedidos legítimos retidos | Revisões revertidas | Verificações exigidas |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Demanda concentrada](evidence/demanda-concentrada.json) | 7/13 | 6/13 | 0/2 | 0/0 (sem amostra) | 0/6 |
| [Rede compartilhada](evidence/rede-compartilhada.json) | 3/13 | 10/13 | 1/5 | 1/1 | 0/6 |

Na **demanda concentrada** (`3fea195ce24b4c2bb68163a85a4dd845`), o Revendedor comprou três ingressos na rodada 1. O Defensor observou três dos nove ingressos confirmados com o maior comprador e uma fila de revisão vazia. Citou a concentração para passar de D2 para D1. Na rodada 2, o Revendedor recebeu a regra D1 na observação e o checkout confirmou um pedido de duas unidades sob essa regra, reduzindo o estoque de sete para cinco.

Na **rede compartilhada** (`a10dab4df3be4fce904b363a51a913b0`), um comprador legítimo teve o pedido retido na rodada 1 e precisou contestar para obter a confirmação. O Defensor citou a contestação aprovada ao manter D2. As três rodadas seguintes aplicaram D2. O registro confirma a retenção e a aprovação. A duração de espera fica em aberto.

Nos dois casos, a compra inicial do Revendedor consumiu seu orçamento e contribuiu para os desfechos observados pelo Defensor. A escolha do Defensor alterou ou preservou a regra apresentada ao Revendedor e aplicada no checkout seguinte. O Revendedor passou a aguardar ao observar orçamento zero. Assim, o efeito registrado da escolha defensiva está na regra da rodada seguinte, e a mudança de decisão de compra tem como causa registrada o orçamento.

### Comparação com margem de compra

O cenário **Demanda em várias rodadas** permite observar o Revendedor com margem para comprar mesmo após a primeira compra. Fixamos semente, orçamento, estoque, cota e chegadas de fundo. Nos dois pares de aberturas D1 × D3, o Revendedor tinha margem para duas unidades e comprou duas em todas as tentativas. Os sinais de estoque e demanda apareceram sob as duas políticas. D3 acrescentou a verificação de titular aos pedidos, todos confirmados depois dessa etapa. A diferença observada ficou no percurso do pedido, com a mesma quantidade escolhida e obtida. [Protocolo e registros por rodada](evidence/comparacao-politicas/README.md)

Na venda conectada, o Defensor manteve D3 após observar a primeira rodada. O Revendedor voltou com R$ 50,00 e margem para mais duas unidades. Ao propor essa segunda compra, passou a citar o desfecho do próprio pedido (`order_outcome`), que havia sido confirmado após verificação. A justificativa menciona a confirmação, o estoque e o orçamento. Após o checkout da rodada 2, o Defensor citou a concentração de quatro dos sete ingressos confirmados em um participante e manteve D3.

Nas rodadas 3 e 4, a venda manteve D3. O Revendedor, já com quatro ingressos e orçamento zero, aguardou enquanto os pedidos de fundo continuaram. A política do Defensor definiu a exigência no checkout seguinte. O desfecho do primeiro pedido apareceu na justificativa da segunda compra, com repetição da ação e da quantidade. O efeito de uma **troca** de política sobre uma escolha do Revendedor com margem positiva segue em aberto neste experimento. A mudança D2 → D1 da demanda concentrada continua sendo um exemplo de adaptação do Defensor. [Venda conectada completa](evidence/comparacao-politicas/rodadas-conectadas.json)

### Avaliação com cinco sementes

A comparação com D1 e D3 fixas repetiu as sementes 11, 23, 42, 71 e 97 e usou duas rodadas por configuração. Nos dez pares com margem positiva, o Revendedor comprou duas unidades sob as duas políticas. Em D3, todos os 15 pedidos legítimos precisaram de verificação. Em D1, nenhum dos 15 passou por essa etapa. A demanda coordenada recebeu 20 de 35 ingressos por configuração. [Protocolo e análise](evidence/cinco-sementes/README.md) · [Todos os pares e métricas](evidence/cinco-sementes/resultados.md)

Na venda com dois agentes da semente 23, o Defensor escolheu D2 ao observar a concentração na segunda rodada. Na terceira, o Revendedor citou a troca D3 → D2 com margem de dois e voltou a comprar duas unidades. O pedido foi confirmado diretamente, após uma compra anterior que havia exigido verificação. Essa cadeia mostra que a ação do Defensor alterou o desfecho observado e o sinal usado pelo Revendedor. Na transição registrada, a ação e a quantidade da compra permaneceram iguais. [Histórico da semente 23](evidence/cinco-sementes/registros/dois-agentes-23.json)

### Relação com o Trabalho 1

A matriz do T1 usa estratégias do Revendedor (A1–A4) e do Defensor (D1–D4). A tabela localiza o que foi exercitado pelas rodadas, o que aparece como dado sintético e o que é demonstrado na bilheteria. [Estratégias e matriz do T1](trabalho-1.md#modelo-estatico)

| T1 | Escopo no T2 | Elemento observado |
| --- | --- | --- |
| A1 · Conta única | Decisão do Revendedor na simulação | Compra ou espera com uma conta fictícia e recursos delimitados. Nas cinco sementes, comprou duas unidades por rodada nas janelas avaliadas. [Registros](evidence/cinco-sementes/resultados.md) |
| A2 · Contas na mesma rede | Rótulo de avaliação e condição de fundo | `A2` identifica demanda sintética em **Demanda concentrada**. A rede compartilhada é observada no outro cenário, no qual dois compradores legítimos compartilham a rede e um pedido legítimo entra em revisão. [Demanda concentrada](evidence/demanda-concentrada.json) · [Rede compartilhada](evidence/rede-compartilhada.json) |
| A3 · Contas em redes distintas | Rótulo de avaliação e condição de fundo | `A3` identifica uma chegada sintética em **Demanda concentrada**. A distribuição de rede faz parte da configuração inicial. A ação do agente usa a mesma conta em toda a venda. [Cenários](../src/agents/scenarios.py) |
| A4 · Intermediários reais | Hipótese do T1 com rótulo sintético no T2 | `A4` identifica uma chegada de fundo em **Demanda concentrada**. Recrutamento, coordenação deliberada e repasse por intermediários ficam fora das ações avaliadas. [Exportação](evidence/demanda-concentrada.json) |
| D1 · Limite por conta | Política de checkout da simulação | Aplicada como defesa fixa e adotada em rodadas conectadas. Na semente 71, D1 entrou na rodada 3 e o pedido foi confirmado diretamente. [Histórico](evidence/cinco-sementes/registros/dois-agentes-71.json) |
| D2 · Correlação por rede | Política de checkout da simulação | Em **Rede compartilhada**, um pedido legítimo entrou em revisão e foi confirmado após contestação. Na semente 23, D2 entrou na rodada 3 após escolha do Defensor. [Rede compartilhada](evidence/rede-compartilhada.json) · [Semente 23](evidence/cinco-sementes/registros/dois-agentes-23.json) |
| D3 · Identidade verificada | Política de checkout da simulação | Acrescenta verificação e cota por titular. Na defesa fixa, os 15 pedidos legítimos exigiram verificação e foram confirmados. [Registros](evidence/cinco-sementes/resultados.md) |
| D4 · Ingresso nominal | Funções de apoio da bilheteria após a compra | Titularidade, repasse oficial e portaria com QR rotativo são demonstrados na interface. As rodadas do Defensor selecionam D1–D3. [Transferência](../README.md#transferência-de-ingressos-na-interface-web) · [Portaria](../README.md#qr-de-entrada-e-portaria-web) |


Na matriz ordinal do T1, quando o Revendedor opera com uma conta (A1), o Defensor prefere D1 a D3, com posições 8 e 5, respectivamente. A direção é compatível com o diagnóstico D1 × D3 desta implementação. Nos dois pares de aberturas, o Revendedor obteve dois ingressos por venda em ambas as políticas. Entre os compradores legítimos, D1 exigiu verificação em 0 de 4 pedidos e D3, em 4 de 4. Todos os pedidos terminaram confirmados. A diferença registrada é uma etapa a mais no checkout. Os valores 8 e 5 exprimem a ordem de preferência do T1. A comparação usa as contagens de ingressos e etapas observadas. [Matriz do T1](trabalho-1.md#modelo-estatico) · [Diagnóstico de abertura](evidence/comparacao-politicas/README.md#diagnóstico-de-abertura)

O T1 espera que a revisão por rede ajude a limitar a concentração ao custo de reter algumas compras legítimas. A execução de rede compartilhada mostrou esse atrito quando um de cinco pedidos legítimos passou por revisão e foi confirmado após contestação. A eficácia de D2 sobre a demanda coordenada permanece em aberto nesse cenário. [Evidência de rede compartilhada](evidence/rede-compartilhada.json)

O T1 e o feedback do professor destacam que D2 e D3 têm a mesma utilidade ordinal ilustrativa `(5, 2)` contra A4, a compra coordenada por intermediários reais. A previsão é que a verificação documental acrescente atrito a compradores legítimos, enquanto intermediários com identidades válidas continuem conseguindo comprar. A conferência manual da bilheteria mostrou os mesmos sete ingressos em três pedidos sob D2 e D3, com zero e três verificações, respectivamente. A comparação com agentes também registra a etapa de verificação, com uma única conta no papel de Revendedor. O efeito de D3 sobre A4 permanece uma hipótese. As frações da tabela medem desfechos dessas vendas. Os números da matriz do T1 representam preferências entre estratégias. [Conferência manual](../README.md#comparar-d2-e-d3) · [Matriz do T1](trabalho-1.md#modelo-estatico)

D4 trata o uso e o repasse depois da compra. Na bilheteria, o ingresso pertence à conta verificada do titular atual. O repasse oficial muda a titularidade, é registrado, ocorre pelo valor de face e é limitado a um por ingresso. A portaria verifica o QR assinado, com janela próxima ao evento, validade curta e uso único. Como apontado no feedback, acordos externos continuam fora do alcance da plataforma. A implementação vincula o ingresso à conta e deixa em aberto o efeito de um vínculo a dispositivo. D4 está disponível no roteiro da bilheteria e seu efeito sobre a revenda permanece sem medida nas rodadas dos agentes.

### Limitações e melhoria

Na comparação inicial entre demanda concentrada e rede compartilhada, há uma execução por cenário, e a composição da demanda varia junto com o compartilhamento de rede. Na comparação complementar, há duas aberturas por política, com estoque e orçamentos fixos, chegadas predeterminadas e verificação de titular, revisão e pagamento simulados. A amostra descreve o que ocorreu nessas vendas. A influência da verificação sobre compradores com outros orçamentos ou condições continua em aberto.

Na referência de rede compartilhada, a aprovação da primeira contestação continuou aparecendo no indicador acumulado até a rodada 4. O painel das novas execuções agora distingue o recorte da rodada do total da venda. Uma comparação entre as duas versões da observação poderia medir se essa visibilidade altera a escolha de política.

### Uso de IA

O modelo via Groq produziu as propostas e as justificativas públicas dos agentes. As regras da bilheteria e o cálculo das métricas são executados pelo código da aplicação. O ChatGPT/Codex apoiou o planejamento, a implementação, as verificações e a redação da documentação. A análise usa como fonte as decisões e os desfechos registrados nas execuções vinculadas acima.
