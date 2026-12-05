# Demonstração do Trabalho 2

[📖 README](../README.md) · [📘 Trabalho 1 — Relatório completo](trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](trabalho-2.md) · **[🎬 Demonstração](demonstracao.md)**

A demonstração percorre uma compra manual, as decisões de dois agentes sobre a mesma venda fictícia e a validação de um ingresso nominal. O checkout é compartilhado entre a bilheteria e a simulação. A simulação usa um estoque próprio e registra separadamente o que cada papel observou, decidiu e produziu na venda. [Arquitetura dos agentes](trabalho-2.md#arquitetura)

## Bilheteria e rodadas

1. Inicie a bilheteria em demonstração, carregue os exemplos e selecione **Ana**. Compre um ingresso na venda D2 e confira o pedido confirmado. [Instruções da bilheteria](trabalho-2.md#bilheteria-web)
2. Selecione **Administração → Simulação** e abra a execução de demanda concentrada `3fea195ce24b4c2bb68163a85a4dd845`. Na rodada 1, o Revendedor compra três unidades. Após o checkout sob D2, o Defensor cita o maior comprador, que tinha três das nove unidades confirmadas, e a ausência de revisões pendentes para propor D1. [Registro de demanda concentrada](evidence/demanda-concentrada.json)
3. Na rodada 2, confira que a venda começa com D1 e sete ingressos. Um pedido de duas unidades é confirmado e restam cinco. O Revendedor passa a aguardar porque seu orçamento chegou a zero. Na rodada 3, D1 permanece, a venda começa com cinco unidades e termina com quatro. [Análise das decisões](trabalho-2.md#análise-dos-resultados)
4. Abra a execução de rede compartilhada `a10dab4df3be4fce904b363a51a913b0`. Na rodada 1, confira o pedido `0f9163f4`, que aparece como **Em revisão** no checkout e **Confirmado** após a contestação. O Defensor citou a contestação aprovada para manter D2. O rótulo de demanda legítima aparece na área de avaliação. [Registro de rede compartilhada](evidence/rede-compartilhada.json)
5. Na bilheteria, abra o QR do titular verificado na janela do evento. Avance o relógio em 30 segundos, confira a recusa do código vencido e registre a entrada com o QR atualizado. A portaria recusa o segundo uso. Essa defesa verifica a apresentação do ingresso e o titular registrado. Acordos externos continuam fora do alcance da plataforma. [Roteiro da portaria](trabalho-2.md#qr-de-entrada-e-portaria-web)

## Trecho de agentes para a próxima gravação

1. Mostre a tabela dos dois pares D1 × D3. Destaque a mesma margem de duas unidades e a compra de duas em todas as aberturas. Mostre o resultado **Aguardando verificação → Confirmado** em D3. [Tabela e exportações](evidence/comparacao-politicas/README.md)
2. Abra a venda conectada `2831b3aaa45b4cce92e698609ff0fb55`. Mostre a primeira rodada sob D3 e a decisão do Defensor de manter a regra. Na rodada 2, destaque o orçamento de R$ 50,00, o máximo de duas unidades e o link do pedido citado em **Sinal citado**. O Revendedor citou a confirmação anterior e comprou duas novamente. [Análise da comparação](trabalho-2.md#comparação-com-margem-de-compra)
3. Passe à rodada 3. A venda herdou D3 e nove ingressos em estoque. O Revendedor aguardou citando orçamento zero, depois de obter os quatro ingressos que havia solicitado. Na conclusão, indique que a ação se repetiu nas aberturas com margem positiva, enquanto D3 alterou a etapa exigida no checkout.

## Onde conferir os registros

Se a execução estiver salva no diretório local de simulações, o painel abre seu histórico pelo ID sem chamar o modelo. Em uma cópia recém-clonada, os mesmos registros de referência estão disponíveis como JSON. A seção de reprodução mostra como ler a política, o estoque e a ligação entre as rodadas em PowerShell. [Rever uma execução sem chave](trabalho-2.md#rever-uma-execução-salva-sem-chave)
