# Demonstração do Trabalho 2

A demonstração percorre uma compra manual, as decisões de dois agentes sobre a mesma venda fictícia e a validação de um ingresso nominal. O checkout é compartilhado entre a bilheteria e a simulação. A simulação usa um estoque próprio e registra separadamente o que cada papel observou, decidiu e produziu na venda. [Arquitetura dos agentes](trabalho-2.md#arquitetura)

## Bilheteria e rodadas

1. Inicie a bilheteria em demonstração, carregue os exemplos e selecione **Ana**. Compre um ingresso na venda D2 e confira o pedido confirmado. [Instruções da bilheteria](../README.md#bilheteria-web)
2. Selecione **Administração → Simulação** e abra a execução de demanda concentrada `3fea195ce24b4c2bb68163a85a4dd845`. Na rodada 1, o Revendedor compra três unidades. Após o checkout sob D2, o Defensor cita o maior comprador, que tinha três das nove unidades confirmadas, e a ausência de revisões pendentes para propor D1. [Registro de demanda concentrada](evidence/demanda-concentrada.json)
3. Na rodada 2, confira que a venda começa com D1 e sete ingressos. Um pedido de duas unidades é confirmado e restam cinco. O Revendedor passa a aguardar porque seu orçamento chegou a zero. Na rodada 3, D1 permanece, a venda começa com cinco unidades e termina com quatro. [Análise das decisões](trabalho-2.md#análise-dos-resultados)
4. Abra a execução de rede compartilhada `a10dab4df3be4fce904b363a51a913b0`. Na rodada 1, confira o pedido `0f9163f4`, que aparece como **Em revisão** no checkout e **Confirmado** após a contestação. O Defensor citou a contestação aprovada para manter D2. O rótulo de demanda legítima aparece na área de avaliação. [Registro de rede compartilhada](evidence/rede-compartilhada.json)
5. Na bilheteria, abra o QR do titular verificado na janela do evento. Avance o relógio em 30 segundos, confira a recusa do código vencido e registre a entrada com o QR atualizado. A portaria recusa o segundo uso. Essa defesa verifica a apresentação do ingresso e o titular registrado. Acordos externos continuam fora do alcance da plataforma. [Roteiro da portaria](../README.md#qr-de-entrada-e-portaria-web)

## Onde conferir os registros

Se a execução estiver salva no diretório local de simulações, o painel abre seu histórico pelo ID sem chamar o modelo. Em uma cópia recém-clonada, os mesmos registros de referência estão disponíveis como JSON. A seção de reprodução mostra como ler a política, o estoque e a ligação entre as rodadas em PowerShell. [Rever uma execução sem chave](trabalho-2.md#rever-uma-execução-salva-sem-chave)
