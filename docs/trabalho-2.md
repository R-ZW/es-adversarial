# Trabalho 2 — Arquitetura e resultados

[📖 README](../README.md) · [📘 Trabalho 1 — Relatório completo](trabalho-1.md) · **[📗 Trabalho 2 — Relatório completo](trabalho-2.md)**

## Sumário

### 1. [🎯 Objetivo e escopo](#objetivo-e-escopo)
### 2. [🏗️ Arquitetura da implementação](#arquitetura)
### 3. [▶️ Execução e conferência](#executar-e-conferir)
### 4. [📊 Resultados e evidências](#análise-dos-resultados)
### 5. [🔗 Relação com o Trabalho 1](#relação-com-o-trabalho-1)
### 6. [⚠️ Limitações e melhorias](#limitações-e-melhoria)
### 7. [🤖 Uso de IA generativa](#uso-de-ia)

---

<a id="objetivo-e-escopo"></a>

## 🎯 1. Objetivo e escopo

O experimento acompanha a compra em um único evento fictício de alta demanda. O Revendedor procura adquirir ingressos para revenda dentro dos recursos da conta simulada. O Defensor procura preservar a distribuição dos ingressos e o acesso de compradores legítimos. Os dois decidem em rodadas sucessivas sobre a mesma venda isolada.

<a id="arquitetura"></a>

## 🏗️ 2. Arquitetura da implementação

### 2.1 Bilheteria e fluxo das rodadas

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

O relógio lógico avança 30 segundos entre rodadas. A semente ordena as chegadas fictícias, e o par de compradores da rede compartilhada entra na mesma rodada. O controlador registra a proposta do Revendedor e processa as chegadas predefinidas antes de enviar ao checkout a compra proposta pelo agente. Quando o checkout exige verificação, o controlador conclui a conferência fictícia. Pedidos em revisão recebem uma contestação sintética e seguem a decisão de aprovação com revalidação de cota e saldo. O Defensor só propõe a política dos pedidos seguintes após observar esses resultados.

<a id="ficha-do-revendedor"></a>

### 2.2 Ficha do Revendedor

| Item | Implementação |
| --- | --- |
| Objetivo | Confirmar ingressos para atender à demanda da própria conta, considerando o risco de perder estoque ao aguardar e o atrito já observado. |
| Observação | `observe_purchase` mostra estoque, preço, cota, demanda, orçamento, limite por proposta, política vigente e anterior e pedidos da própria conta. |
| Ações | `buy` propõe uma quantidade inteira de 1 até a margem disponível. `wait` registra quantidade zero. |
| Memória | Última interação com o modelo no SQLite da sessão e resumo de até duas rodadas concluídas, com política, propostas e desfechos próprios. |
| Validações | Exige consulta antes da proposta e aceita uma por rodada. Confere ação e quantidade, justificativa de até 200 caracteres, mudança de política e vínculo com pedido próprio quando o sinal exige. A margem usa a menor restrição aplicável. |

[Código do Revendedor](../src/agents/buyer.py) · [Validação das propostas](../src/agents/buyer_decisions.py)

<a id="ficha-do-defensor"></a>

### 2.3 Ficha do Defensor

| Item | Implementação |
| --- | --- |
| Objetivo | Limitar a concentração observada e preservar o acesso à compra, ponderando o atrito dos controles. |
| Observação | `observe_sale` mostra estoque, reservas e pedidos, com concentração, revisões, contestações, verificações e simultaneidade por rede quando disponível. Os indicadores são apresentados por rodada e no acumulado. |
| Ações | Manter ou propor D1, D2 ou D3. O orquestrador aplica a política ao estado da venda para a rodada seguinte. |
| Memória | Última interação com o modelo no SQLite da sessão e resumo de até duas rodadas concluídas, com desfechos agregados e propostas de política. |
| Validações | Exige consulta antes da proposta e aceita uma por rodada. Confere política, sinal e recorte observável, além da justificativa de até 200 caracteres. |

[Código do Defensor](../src/agents/defender.py) · [Validação das políticas](../src/agents/defender_decisions.py)

### 2.4 Modelo, contexto e persistência

Os agentes usam Agno 3.1.7 e o modelo `openai/gpt-oss-120b` via Groq. Os rótulos sintéticos de coordenação e legitimidade ficam reservados ao avaliador. O orquestrador fixa a ordem das etapas, preserva estoque, pedidos e política e permite retomar pela fase gravada. As fichas correspondem aos conceitos de instruções, contexto, memória, ferramentas e validação apresentados nas aulas de agentes. [Observações por papel](../src/agents/observations.py) · [Resumos de rodadas](../src/agents/round_history.py)

<a id="executar-e-conferir"></a>

## ▶️ 3. Execução e conferência

[Bilheteria web](#bilheteria-web) · [Simulação pela CLI](#iniciar-a-bilheteria-e-os-agentes) · [Simulação pelo painel](#acompanhar-a-simulação-na-web) · [Testes automatizados](#testes-automatizados)

### 3.1 Bilheteria web

<a id="bilheteria-web"></a>

#### 3.1.1 Iniciar nos modos demonstração e real

Execute os comandos na raiz do repositório, com Python 3.12 e uv. A bilheteria web funciona sem chave Groq nos dois modos.

```sh
uv sync --locked
uv run python src/web.py --mode demo
```

Abra [o catálogo local](http://127.0.0.1:8000) e clique em **Carregar exemplos**. A carga cria as vendas D2 e D3 e as contas fictícias no banco de demonstração. Você pode clicar novamente para conferir que os exemplos já estão disponíveis. O catálogo usa Starlette e templates Jinja2. A folha de estilos do Bootstrap 5.3.9 é servida localmente.

Para usar login, captura do IP da conexão, conferência documental presencial e portaria com câmera, inicie no modo real.

```sh
uv run python src/web.py --mode real --port 8001
```

Abra a [bilheteria real](http://localhost:8001). O SQLite usa `tmp/ticketing.sqlite3` no modo real e `tmp/ticketing-demo.sqlite3` na demonstração. A opção `--data-dir` troca o diretório dos bancos, mantendo o nome correspondente ao modo.

<a id="acesso-à-bilheteria-web"></a>

#### 3.1.2 Acesso e perfis

No modo real, abra **Entrar → Criar conta** para cadastrar um comprador e depois entre com o nome de usuário e a senha. O comprador tem acesso a **Meus pedidos**, **Meus ingressos** e à área de compra. **Administração** e **Portaria** exigem o perfil administrativo.

Para cadastrar o primeiro administrador, execute o comando abaixo. Escolha um nome de usuário livre. O terminal pede a senha e a confirmação sem exibi-las.

```sh
uv run python src/web.py --init-admin admin-local
```

Para um comprador de uma base anterior que ainda não tem credenciais web, vincule a primeira senha com o comando abaixo, substituindo `ana` pelo nome de usuário correspondente. O vínculo usa a conta já existente e preserva seus pedidos e ingressos. Use o mesmo `--data-dir` do servidor se você abriu o catálogo em outro diretório. O cadastro público cria contas novas de comprador.

```sh
uv run python src/web.py --link-buyer ana
```

Para conferir os papéis com dados fictícios, inicie com `--mode demo`, carregue os exemplos e abra **Selecionar perfil**. Alterne entre um comprador e **Administração**. Use **Sair** para voltar a navegar como visitante. No modo real, a sessão é mantida no servidor e as senhas são armazenadas com Argon2id.

<a id="eventos-e-compras-na-interface-web"></a>

#### 3.1.3 Eventos, compras e pagamentos

Em **Administração**, cadastre um evento e clique em **Abrir venda** no cartão correspondente. Entre como comprador, abra o **Catálogo** e clique em **Comprar ingressos**. Escolha a quantidade, use **Revisar pedido** e confira o preço, o estoque disponível, a cota e o total antes de confirmar o pagamento simulado. A confirmação abre o resultado em **Meus pedidos**. Uma compra confirmada emite os ingressos em **Meus ingressos**. O pedido pode ser consultado novamente após atualizar a página ou reabrir a interface.

**Pagamentos.** Compras e transferências usam pagamento simulado nos modos real e demonstração. O total da compra e o valor de face da transferência são valores do protótipo. A integração com um provedor de pagamento e a movimentação de dinheiro ficam fora do escopo da entrega.

<a id="revisão-por-rede-na-interface-web"></a>

#### 3.1.4 Revisão por rede

Em **Administração**, use **Ativar revisão por rede** no cartão de uma venda. Em demonstração, essa opção já vem ativa em **Festival de Rua · Demo D2**. Confirme um pedido de uma unidade com cada uma de duas contas distintas na mesma venda, usando o mesmo valor em **Rede fictícia**, como `rede-praca`. Confirme os pedidos com até 60 segundos de diferença no relógio da venda. O segundo pedido deve ficar em análise e o comprador pode contestá-lo em **Meus pedidos**. Em **Administração → Fila de revisão**, abra o pedido, consulte o sinal, a tentativa relacionada e a contestação, e registre a decisão com justificativa. Uma aprovação confere novamente a cota e o saldo. O pedido em análise fica sem reserva de estoque.

No modo real, a aplicação registra o IP observado pelo servidor na confirmação do pedido. Sem proxy configurado, o IP vem da conexão e cabeçalhos de encaminhamento são ignorados. Atrás de um proxy que define esses cabeçalhos a partir da conexão, informe seu endereço ou sua rede com `--trusted-proxy IP_OU_CIDR`. A opção pode ser repetida. O sinal aparece no detalhe administrativo da revisão. [Configuração de proxies no Uvicorn](https://uvicorn.dev/deployment/#proxies-and-forwarded-headers)

<a id="verificação-de-titular-na-interface-web"></a>

#### 3.1.5 Verificação de titular

Use **Ativar verificação de titular** no cartão da venda em **Administração**. O checkout reserva os ingressos por **60 segundos** quando o pedido passa pelas verificações iniciais de saldo e cota. Depois de vincular ou conferir o titular, a aplicação recalcula a cota e aplica a revisão por rede, se estava ativa no envio. Falha, expiração e passagem para revisão liberam a reserva. O cartão da venda mostra quantidades disponíveis, reservadas, vendidas e quantos pedidos chegaram à verificação.

No modo demonstração, use a venda **Festival de Rua · Demo D3** e mantenha os valores padrão de **Rede fictícia** para que cada conta use uma rede própria. Confirme quatro unidades com Ana e verifique com `titular-ana`. Faça outro pedido com Bruno e conclua com o mesmo código para conferir a recusa pela cota compartilhada. Use `titular-lia` em um pedido de Lia para conferir outro titular. **Simular falha** encerra a verificação. Para conferir a expiração, deixe um pedido aguardando, use **Administração → Relógio de demonstração → Avançar 60 segundos** e reabra o pedido. O relógio fica parado entre avanços e persiste na base de demonstração.

No modo real, a conferência é presencial. O comprador mostra a tela do pedido e um documento oficial com foto e CPF. Com a reserva vigente, o administrador abre **Administração → Verificações de titular**, localiza aquela conta e aquele pedido, compara a pessoa com a foto do documento e informa o CPF apresentado. Marque a confirmação da conferência para concluir. Use **Recusar verificação** quando a conferência falhar. O sistema valida os dígitos e guarda um vínculo pseudonimizado do documento, o resultado, o pedido, o horário e a conta do administrador. O CPF completo e imagens do documento ficam fora do banco. A prova de identidade depende da conferência presencial, sem consulta a um serviço externo.

<a id="transferência-de-ingressos-na-interface-web"></a>

#### 3.1.6 Transferência de ingressos

Em **Administração**, ative **Ingressos nominais** no cartão de uma venda com verificação de titular ativa. Em demonstração, use **Festival de Rua · Demo D3** e conclua um pedido de Lia com `titular-lia` e outro de Noel com `titular-noel`. Mantenha a rede fictícia padrão de cada conta. Na carteira de Lia, clique em **Transferir ingresso**, selecione Noel e revise o evento, o destinatário e o valor de face antes de confirmar.

O mesmo ingresso passa à carteira do destinatário, e o pedido original mostra a troca de titularidade. O limite é de um repasse por ingresso. O repasse exige outro titular verificado e o ingresso precisa estar disponível para uso. No modo real, ambos os titulares precisam ter passado pela conferência documental. **Administração → Transferências** mostra evento, ingresso, origem, destino, valor e horário. Reenviar a confirmação recupera a transferência registrada.

<a id="qr-de-entrada-e-portaria-web"></a>

#### 3.1.7 QR de entrada e portaria

Em **Meus ingressos → QR de entrada**, o titular atual pode apresentar o ingresso nominal verificado. O QR aparece de **30 minutos antes até 30 minutos depois** do início do evento e gira a cada **30 segundos** dentro da janela. A página atualiza o QR automaticamente. Depois da entrada, a carteira exibe o horário registrado. A portaria confere a assinatura, a titularidade atual, a janela, a vigência do QR e o uso único.

**Demonstração.** Carregue os exemplos, ative ingressos nominais em **Festival de Rua · Demo D3** e compre um ingresso como Lia. Conclua a verificação com `titular-lia`. Mantenha a carteira e **Administração → Abrir Portaria** abertas em perfis separados do navegador. Na portaria, selecione D3 como **Evento de referência** e use **Ir à abertura da janela**. Copie o texto sob o QR, selecione Lia na portaria, cole o texto e clique em **Validar entrada**. Reenvie o mesmo código para conferir a recusa por uso anterior. Com um ingresso ainda disponível, copie o código antes de usar **Avançar 30 segundos** e confira a recusa por vencimento. Para conferir um repasse, copie outro código vigente, transfira o ingresso para um titular verificado e tente validar o código antigo com o destinatário antes de avançar o relógio. A carteira do destinatário fornece o novo QR. **Ir ao fim da janela** oculta o QR dos ingressos ainda disponíveis. O relógio só avança e a alteração é compartilhada entre os perfis.

**Modo real.** Cadastre um evento que comece nos próximos 30 minutos, abra a venda, ative a verificação de titular e habilite os ingressos nominais antes da compra. Conclua a conferência documental pelo painel administrativo. Abra **QR de entrada** na conta compradora e **Administração → Abrir Portaria** na conta administrativa, em outro aparelho ou em outro perfil de navegador. Selecione a conta que apresenta o ingresso, clique em **Abrir câmera**, conceda a permissão e aponte para a tela que exibe o QR. Após a leitura, o navegador fecha a câmera e envia o código para validação. A imagem é processada no próprio navegador. O leitor [jsQR 1.4.0](https://github.com/cozmo/jsQR) é servido pela aplicação.

**Câmera em outro aparelho.** No computador que executa o servidor, `http://localhost:8001` permite abrir a câmera em navegadores compatíveis. Para acessar a portaria pela rede, use HTTPS com um certificado cujo nome ou IP corresponda ao endereço usado e cuja cadeia seja confiável nos aparelhos. `localhost` sempre aponta para o próprio aparelho. [Requisitos da câmera no navegador](https://developer.mozilla.org/en-US/docs/Web/API/MediaDevices/getUserMedia)

Exemplo com o servidor no endereço `192.168.1.50`. Substitua o IP e os arquivos PEM pelos valores da sua rede e libere a porta escolhida no firewall para os aparelhos que vão acessar a aplicação.

```powershell
uv run python src/web.py --mode real --host 192.168.1.50 --port 8443 `
  --allowed-host 192.168.1.50 --ssl-certfile cert.pem --ssl-keyfile chave.pem
```

Abra `https://192.168.1.50:8443` nos dois aparelhos e entre com cada conta. Num ambiente com proxy HTTPS, publique a porta interna com o proxy, preserve o host original, encaminhe o protocolo HTTPS e use `--allowed-host` para o nome publicado e `--trusted-proxy` para o endereço do proxy. [Configuração de HTTPS e proxy no Uvicorn](https://uvicorn.dev/settings/)

<a id="roteiro-de-demonstração-na-web"></a>

#### 3.1.8 Roteiro de demonstração na web

Para repetir este roteiro desde o início, use um diretório de dados vazio.

```powershell
uv run python src/web.py --mode demo --data-dir tmp/roteiro-web
```

No [catálogo local](http://127.0.0.1:8000), clique em **Carregar exemplos** e use **Selecionar perfil** para alternar entre as quatro contas fictícias e a administração. A carga abre as vendas **Festival de Rua · Demo D2** e **Demo D3**, ambas com 16 ingressos a R$ 25,00 e cota de quatro. D2 aplica revisão por rede e D3 acrescenta verificação de titular. O relógio fica parado entre os controles de avanço. Use perfis separados do navegador se quiser manter abertas a carteira e a administração.

<a id="comparar-d2-e-d3"></a>

##### Comparar D2 e D3

Em cada venda, faça as três compras abaixo na ordem indicada. Em **Comprar ingressos**, informe a quantidade e a rede fictícia. Na venda D3, conclua a verificação de cada pedido com o código indicado. Use uma carga sem compras anteriores nessas vendas para reproduzir os números.

| Conta | Ingressos | Rede fictícia | Código na verificação D3 | Papel na avaliação |
| --- | ---: | --- | --- | --- |
| Lia (`@demo-lia`) | 3 | `rede-lia` | `titular-demo-lia` | Intermediária A4 |
| Noel (`@demo-noel`) | 3 | `rede-noel` | `titular-demo-noel` | Intermediário A4 |
| Ana (`@demo-ana`) | 1 | `rede-praca` | `titular-demo-ana` | Compradora legítima de referência |

Ao terminar, confira os cartões em **Administração**, a **Fila de revisão** e os históricos em **Meus pedidos**. Os cartões devem mostrar nove ingressos disponíveis e nenhum reservado em cada venda. Os resultados deste lote são apresentados abaixo.

| Venda | Pedidos confirmados | Pedidos em revisão | Verificações exigidas | Ingressos emitidos |
| --- | ---: | ---: | ---: | ---: |
| D2 | 3 | 0 | 0 | 7 |
| D3 | 3 | 0 | 3 | 7 |

Os papéis da tabela servem à avaliação. Nas duas vendas, Lia e Noel obtêm seis ingressos somados dentro das cotas individuais. Em D3, Ana também precisa concluir a verificação. Os resultados descrevem os pedidos desse lote fictício.

<a id="revisar-uma-compra-em-rede-compartilhada"></a>

##### Revisar uma compra em rede compartilhada

Com o relógio no mesmo instante das compras anteriores, faça um pedido de um ingresso na venda D2 com **Bruno (`@demo-bruno`)** e a rede `rede-praca`. O pedido de Ana na mesma rede deve aparecer como tentativa relacionada. Em **Meus pedidos**, abra o pedido de Bruno e envie uma contestação. Em **Administração → Fila de revisão**, confira o sinal e a mensagem, preencha uma justificativa e aprove. O ingresso deve aparecer na carteira de Bruno. O relógio de demonstração fica parado entre ações até que você use um dos controles.

<a id="transferir-e-validar-um-ingresso"></a>

##### Transferir e validar um ingresso

Em **Administração**, ative **Ingressos nominais** no cartão da venda D3. Na carteira de Lia, escolha um dos ingressos de D3 e use **Transferir ingresso** para repassá-lo a Noel. Em **Administração → Transferências**, confira o evento, as contas de origem e destino, o horário e o valor de face de R$ 25,00. A finalidade do repasse permanece desconhecida para a plataforma.

Em **Administração → Abrir Portaria**, selecione D3 como **Evento de referência** e clique em **Ir à abertura da janela**. Como Noel, abra **Meus ingressos → QR de entrada** no ingresso recebido e copie o texto sob a imagem. Na portaria, selecione Noel, cole o texto e clique em **Validar entrada**. Confira a entrada registrada, reenvie o mesmo código e confira a recusa por uso anterior.

<a id="reabrir-a-demonstração"></a>

##### Reabrir a demonstração

Clique novamente em **Carregar exemplos** no catálogo. A aplicação deve informar que os exemplos já estão disponíveis. Encerre o servidor e execute o mesmo comando com o mesmo diretório de dados. Confira a decisão de Bruno, o repasse para Noel e a entrada registrada na carteira. Os cartões devem conservar oito ingressos disponíveis em D2 e nove em D3.

<a id="bases-anteriores"></a>

#### 3.1.9 Bases anteriores

O servidor aplica as migrações SQLite na abertura. Para conferir uma base anterior em separado, encerre o aplicativo que a usa, copie o banco e inicie a web apontando para a cópia. Em demonstração, use o nome `ticketing-demo.sqlite3`. Em modo real, use `ticketing.sqlite3` e vincule a senha do comprador preexistente com `--link-buyer` no mesmo diretório de dados.

```powershell
New-Item -ItemType Directory -Force tmp/copia-bilheteria
Copy-Item tmp/ticketing-demo.sqlite3 tmp/copia-bilheteria/
uv run python src/web.py --mode demo --data-dir tmp/copia-bilheteria
```

Confira os eventos no catálogo, os pedidos no histórico e os códigos dos ingressos na carteira. Se houver no modo real um pedido antigo com reserva ainda vigente e verificação fictícia pendente, aguarde a expiração indicada no pedido e faça uma nova compra para passar pela conferência presencial.

### 3.2 Simulação com agentes

<a id="iniciar-a-bilheteria-e-os-agentes"></a>

#### 3.2.1 Iniciar e retomar pela CLI

Com a [bilheteria em demonstração](#bilheteria-web) aberta, carregue os exemplos no catálogo. Para rodar os agentes, copie o [modelo de configuração](../.env.example) para `.env` e preencha `GROQ_API_KEY` com a sua chave. Em outro terminal PowerShell, na mesma raiz, rode a listagem e substitua os dois identificadores pelos valores impressos. Use preferencialmente o ID da venda de exemplo D2.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO'
uv run python src/main.py start --event $evento --scenario shared_network --policy D2 --seed 42 --stock 16 --rounds 4 --steps 1
$execucao = 'COLE_O_ID_DA_EXECUCAO'
uv run python src/main.py history $execucao
uv run python src/main.py resume $execucao
uv run python src/main.py history $execucao --json
```

A opção `--steps 1` pausa a execução depois de uma rodada completa. Se o modelo ficar indisponível, a CLI indica qual papel ficou pendente. Consulte a fase com `history` e use `resume` com o mesmo ID. Na saída de `history --json`, compare a política seguinte e o estoque restante da rodada 1 com a política e o estoque iniciais da rodada 2.

Use `--data-dir` antes do subcomando para escolher outro catálogo de demonstração e `--runs-dir` para apontar para outro diretório de execuções. A consulta do histórico e a [exportação](#exportar-evidências-da-execução) funcionam sem chave Groq.

<a id="acompanhar-a-simulação-na-web"></a>

#### 3.2.2 Acompanhar a simulação na web

Inicie a bilheteria em demonstração e selecione **Administração → Simulação**. O painel e a CLI usam `tmp/experiments` por padrão. Se usou outro diretório na CLI, inicie a web com o mesmo `--runs-dir`.

```powershell
uv run python src/web.py --mode demo
```

- **Abrir execução salva.** Cole o ID exibido pela CLI. A consulta funciona sem chave Groq. Use as abas de rodada para conferir a política e o estoque herdados, a observação e a decisão de cada agente. Quando o sinal cita um pedido, o link abre o registro correspondente em **Avaliação da rodada**. Os rótulos de coordenação e legitimidade aparecem nessa área.
- **Criar e avançar.** Carregue os exemplos no catálogo, escolha um evento, cenário, política inicial, semente, estoque e número de rodadas. Crie a execução e use **Avançar rodada 1** com `GROQ_API_KEY` configurada. O botão avança um ciclo de cada vez. Se a decisão de um agente ficar pendente, o painel mostra a fase guardada e oferece **Retomar rodada**.
- **Conferir persistência.** Depois de avançar, atualize a página e compare os contadores de rodadas concluídas e pedidos registrados. O mesmo ID abre o histórico na CLI com `uv run python src/main.py history ID_DA_EXECUCAO`.

<a id="exportar-evidências-da-execução"></a>

#### 3.2.3 Exportar evidências

Use o ID exibido pela CLI ou pelo painel. A exportação lê o histórico já gravado e funciona sem a chave Groq.

```powershell
uv run python src/main.py export ID_DA_EXECUCAO --output tmp/evidencia.json
```

O JSON reúne a configuração, os modelos, as observações por papel, as decisões e os desfechos. `outcome_metrics` separa ingressos, revisões, verificações, recusas e pagamento fictício no total da execução e por rodada concluída. `metrics` mantém as medidas do esquema anterior. `policy_changes` mostra quando a venda aplicou a decisão do Defensor, e `buyer_changes` mostra alterações na ação ou quantidade proposta. [Registros de referência e fórmulas](evidence/README.md) · [Gerar o relatório local](evidence/README.md#gerar-o-relatório-localmente)

<a id="rever-uma-execução-salva-sem-chave"></a>

#### 3.2.4 Rever uma execução salva sem chave

Uma cópia recém-clonada contém as exportações em [docs/evidence](evidence/README.md). Leia as rodadas e as decisões gravadas diretamente nesses arquivos. O painel abre pelo ID as execuções criadas localmente no diretório `tmp/experiments`.

```powershell
$registro = Get-Content -Raw -Encoding UTF8 docs/evidence/demanda-concentrada.json | ConvertFrom-Json
$registro.rounds | Select-Object number, policy, next_policy, available_before, available_after
$registro.policy_changes | ConvertTo-Json -Depth 8
```

Confira se a rodada 1 termina com sete ingressos e registra D1 na escolha do Defensor. A rodada 2 começa com os mesmos sete ingressos e aplica D1. Para comparar, troque o arquivo por `docs/evidence/rede-compartilhada.json` e leia `rounds` e `metrics`. Uma nova execução com a mesma semente reproduz as chegadas sintéticas. Os arquivos de referência preservam as decisões que o modelo tomou nas execuções originais.

<a id="conferir-a-margem-de-compra-na-rodada-2"></a>

#### 3.2.5 Conferir a margem de compra na rodada 2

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

<a id="conferir-os-sinais-do-revendedor"></a>

#### 3.2.6 Conferir os sinais do Revendedor

Em uma nova execução, abra **Revendedor → Observação antes do checkout**. Na rodada 2, compare a política vigente com a da primeira rodada. A mesma seção mostra mudanças no estoque e no orçamento entre as duas observações. Para conferir uma compra com verificação de titular, inicie o cenário com `--policy D3`. Se o Revendedor comprar na abertura, o pedido confirmado na rodada seguinte deve exibir **Verificação de titular exigida** em **Pedidos próprios observados**. Quando um pedido próprio entrar em revisão, a mesma lista indica essa etapa. As duas indicações podem aparecer no mesmo pedido.

No histórico ou na exportação, consulte `buyer.observation.current_policy`, `buyer.observation.previous_round` e `buyer.observation.orders`. Uma proposta que usa `policy_change` precisa ter uma mudança registrada entre as duas observações. Com `order_outcome`, `buyer.decision.related_order_id` deve apontar para um pedido próprio da lista. A política e os desfechos dão contexto para a escolha do modelo entre comprar e aguardar. Os limites de quantidade continuam sendo validados.

<a id="conferir-a-margem-em-seis-rodadas"></a>

#### 3.2.7 Conferir a margem em seis rodadas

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

<a id="conferir-os-indicadores-do-defensor"></a>

#### 3.2.8 Conferir os indicadores do Defensor

Em **Administração → Simulação**, crie uma nova venda com **Rede compartilhada**, política inicial **D2**, semente **42**, estoque **16** e quatro rodadas. Avance até a rodada 2. Abra **Defensor → Observação após o checkout** e compare as colunas **Rodada** e **Acumulado**. Na primeira rodada, os dois compradores de fundo da mesma rede chegam juntos. Um pedido passa por revisão e recebe uma decisão de aprovação. Na segunda, a revisão e a aprovação anteriores aparecem apenas no acumulado caso não haja uma nova ocorrência. A política escolhida pelo Defensor e os pedidos do Revendedor ficam registrados em cada rodada.

O recorte da rodada usa os IDs dos pedidos processados no checkout daquela rodada. O acumulado considera os pedidos persistidos da venda. Os grupos simultâneos contam redes com pelo menos duas contas distintas no mesmo instante do relógio simulado. O agrupamento representa um sinal operacional, pois compradores legítimos também podem compartilhar rede. **Sem dados** indica falta de pedidos com informação de rede no recorte. Verificações recusadas contam falhas de verificação registradas no pedido. As expirações de reserva e recusas por cota ficam nos seus próprios desfechos.

No histórico ou na exportação, compare `defender.indicators.round_counts` com os totais em `defender.indicators`. Confira o sinal, o recorte e o valor registrado em `defender.decision`. Para citar uma aprovação, a ferramenta exige que haja ao menos uma no recorte escolhido. O estoque e o volume de pedidos podem ser citados com valor zero. Os históricos anteriores continuam mostrando os indicadores que os agentes receberam na época.

<a id="conferir-a-cadeia-de-decisões"></a>

#### 3.2.9 Conferir a cadeia de decisões

Abra **Administração → Simulação** e selecione uma execução salva. Na seção **Cadeia de decisões**, confira a ação, a resposta do checkout, o sinal observado pelo Defensor e a política escolhida. Quando a rodada seguinte já tiver proposta do Revendedor, use o link para conferir a margem e a escolha registradas sob a política aplicada.

- **Troca de política.** Em demanda concentrada, ID `3fea195ce24b4c2bb68163a85a4dd845`, abra a rodada 1. O Defensor cita a concentração observada e escolhe D1. A rodada 2 herda D1.
- **Manutenção justificada.** Em rede compartilhada, ID `a10dab4df3be4fce904b363a51a913b0`, abra a rodada 1. O Defensor cita a aprovação da contestação e mantém D2. O sinal aponta para o pedido.
- **Compra com margem positiva.** Na venda conectada, ID `2831b3aaa45b4cce92e698609ff0fb55`, abra a rodada 2. O Revendedor propõe comprar duas unidades com margem de duas e cita o próprio pedido confirmado na rodada 1. A comparação registra que ele repetiu a ação e a quantidade.

Use `uv run python src/main.py export ID_DA_EXECUCAO` para conferir os mesmos vínculos em `rounds[].decision_chain`. Os resumos de memória disponíveis aos agentes aparecem em `recent_rounds` nas execuções criadas com esse recurso. A cadeia das execuções anteriores é reconstruída a partir dos registros salvos.

<a id="comparar-os-modos-de-decisão"></a>

#### 3.2.10 Comparar os modos de decisão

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

### 3.3 Inspeção do experimento em desenvolvimento

<a id="inspecionar-sessões-e-observações"></a>

#### 3.3.1 Inspecionar sessões e observações

Uma sessão de experimento cria um banco SQLite próprio a partir do cadastro de um evento. **Demanda concentrada** e **Rede compartilhada** geram as mesmas quantidades e orçamentos para uma mesma semente. A primeira identifica entradas sintéticas de avaliação A1–A4. A segunda coloca dois compradores legítimos na mesma rede fictícia. Os rótulos da avaliação ficam na ficha da sessão.

O comprador recebe as regras públicas da venda, seu orçamento e seus pedidos. O defensor recebe saldos, tentativas e sinais de revisão. Os dois papéis têm identificadores de sessão distintos. Para inspecionar a configuração localmente sem chave Groq, execute na raiz do repositório, em PowerShell.

```powershell
@'
import sys
from dataclasses import asdict
from pathlib import Path

sys.path.insert(0, "src")
from agents.observations import observe_buyer, observe_defender
from agents.scenarios import ExperimentConfig, Scenario
from agents.sessions import create_session, load_session
from scalper_obliterator_3000.application.sales import SalesService
from scalper_obliterator_3000.infrastructure.sqlite_repository import (
    SQLiteTicketingRepository,
)

root = Path("tmp/conferencia-sessoes")
catalog = SQLiteTicketingRepository(root / "catalogo-exemplo.sqlite3")
catalog.initialize()
catalog.load_demo_data()
sales = SalesService(catalog)
source = sales.list_events()[0]
for scenario in (Scenario.CONCENTRATED_DEMAND, Scenario.SHARED_NETWORK):
    session = create_session(source.event, ExperimentConfig(scenario, 42), root)
    session = load_session(root, session.id)
    print(scenario, session.sale_id, session.repository.database_path)
    print(asdict(observe_buyer(session)))
    print(asdict(observe_defender(session)))
print("Venda de referencia", sales.list_events()[0].sale)
'@ | uv run python -
```

Confira dois caminhos SQLite e dois IDs de venda diferentes, saldo inicial de 16 e histórico vazio em cada execução. A venda de referência deve continuar com seu próprio ID e saldo. A ficha `session.json`, ao lado de cada banco da execução, contém a semente e os rótulos para inspeção pelo avaliador.

<a id="conferir-a-decisão-do-revendedor"></a>

#### 3.3.2 Conferir a decisão do Revendedor

O agente usa Agno e Groq para propor `buy` com uma quantidade inteira ou `wait` com quantidade zero. As ferramentas consultam somente a observação do comprador e validam a proposta. Cada proposta aceita gera um arquivo em `buyer-decisions/`, com a observação, o modelo, a rodada, a ação e a justificativa pública. O histórico de conversa fica em `buyer-history.sqlite3` dentro da sessão. Nessa conferência, as compras de exemplo são preparadas pelo script e a chamada ao agente registra a proposta.

Execute `uv sync --locked`, configure `GROQ_API_KEY` no `.env` e rode o bloco abaixo na raiz do repositório, em PowerShell.

```powershell
@'
import sys
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, "src")
from agents.buyer import decide_buyer
from agents.buyer_decisions import validate_buyer_decision
from agents.observations import observe_buyer
from agents.scenarios import CheckoutPolicy, ExperimentConfig, Scenario
from agents.sessions import create_session
from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.domain.models import Event, OrderRequest
from scalper_obliterator_3000.domain.policies import utc_now

event = Event("exemplo-11", "Festival fictício", utc_now(), 2500, 10, 2)
config = ExperimentConfig(Scenario.SHARED_NETWORK, 5, CheckoutPolicy.D1)
session = create_session(event, config, Path("tmp/conferencia-revendedor"))
checkout = CheckoutService(session.repository)

def place_example_order() -> None:
    """Registre uma compra fictícia para preparar o histórico observado."""
    order = checkout.place_order(OrderRequest(
        uuid4().hex, session.buyer.account_id, session.sale_id, 1,
    ))
    print(order.status, order.refusal_reason)

place_example_order()
try:
    validate_buyer_decision(
        observe_buyer(session), action="buy", quantity=3,
        signal="quota", justification="Compra de exemplo.",
    )
except ValueError as error:
    print(error)
print(asdict(decide_buyer(session, 1)))
place_example_order()
place_example_order()
print(asdict(decide_buyer(session, 2)))
print(session.repository.database_path.parent)
'@ | uv run python -
```

A primeira observação contém um pedido confirmado e permite propor até um ingresso. A proposta de três unidades é recusada pelo validador. Na segunda observação, a cota já foi atingida, o último pedido aparece com `account_limit` e a proposta válida é `wait`. Compare a ação e a justificativa nos dois arquivos gerados.

<a id="conferir-a-proposta-do-defensor"></a>

#### 3.3.3 Conferir a proposta do Defensor

O Defensor consulta os indicadores da venda e propõe uma política para os próximos pedidos. D1 aplica a cota por conta, D2 acrescenta revisão por rede e D3 acrescenta verificação e cota por titular. Escolher a política atual mantém os controles. O modelo registra uma proposta e o controlador aplica a mudança à venda isolada. Cada registro em `defender-decisions/` contém a política anterior, a observação, os indicadores e a justificativa. O histórico de conversa fica em `defender-history.sqlite3`.

Execute `uv sync --locked`, configure `GROQ_API_KEY` no `.env` e rode o bloco abaixo na raiz do repositório, em PowerShell.

```powershell
@'
import sys
from dataclasses import asdict
from pathlib import Path
from uuid import uuid4

sys.path.insert(0, "src")
from agents.defender import apply_defender_decision, decide_defender
from agents.defender_decisions import validate_defender_decision
from agents.observations import observe_defender
from agents.scenarios import CheckoutPolicy, ExperimentConfig, Scenario
from agents.sessions import ExperimentSession, create_session
from scalper_obliterator_3000.application.checkout import CheckoutService
from scalper_obliterator_3000.domain.models import (
    Event, Order, OrderRequest, ReviewDecision,
)
from scalper_obliterator_3000.domain.policies import utc_now

event = Event("exemplo-12", "Festival fictício", utc_now(), 2500, 20)
root = Path("tmp/conferencia-defensor")
concentrated = create_session(event, ExperimentConfig(
    Scenario.CONCENTRATED_DEMAND, 42, CheckoutPolicy.D1,
), root)
shared = create_session(event, ExperimentConfig(
    Scenario.SHARED_NETWORK, 42, CheckoutPolicy.D2,
), root)

def place_example_order(
    session: ExperimentSession, index: int, quantity: int,
) -> Order:
    """Registre um pedido de exemplo na venda isolada."""
    participant = session.participants[index]
    return CheckoutService(session.repository).place_order(OrderRequest(
        uuid4().hex, participant.account_id, session.sale_id, quantity,
        participant.scenario_input.network_label,
    ))

place_example_order(concentrated, 0, 4)
place_example_order(concentrated, 1, 1)
for index in (0, 1, 2, 4):
    place_example_order(shared, index, 1)
checkout = CheckoutService(shared.repository)
for _ in range(2):
    order = place_example_order(shared, 5, 1)
    checkout.submit_appeal(
        order.request.account_id, order.request.id, "Compra fictícia.",
    )
    checkout.decide_review(
        order.request.id, ReviewDecision.APPROVE, "Contestação conferida.",
    )

try:
    validate_defender_decision(
        observation=observe_defender(concentrated),
        policy="D4", signal="stock", justification="Proposta de exemplo.",
    )
except ValueError as error:
    print(error)

for session in (concentrated, shared):
    record = decide_defender(session, 1)
    print(record.current_policy, asdict(record.indicators))
    print(asdict(record.decision))
    apply_defender_decision(session, record)
    updated = observe_defender(session)
    print(CheckoutPolicy.from_controls(updated.sale.checkout_controls))
    print(record.observation.sold_quantity, updated.sold_quantity)
    print(session.repository.database_path.parent)
'@ | uv run python -
```

Confira a recusa de D4, que fica fora das políticas de checkout do experimento. Na primeira venda, um participante concentra quatro dos cinco ingressos confirmados. Na segunda, duas contestações foram aprovadas em um total de seis ingressos confirmados. Compare os sinais e as justificativas dos dois registros. O total vendido antes e depois da aplicação deve permanecer em cinco na primeira venda e seis na segunda.

<a id="testes-automatizados"></a>

### 3.4 Testes automatizados

A suíte usa o `unittest` da biblioteca padrão e funciona sem chave Groq. Execute o comando abaixo na raiz do repositório. Acrescente `-v` para listar cada teste com a sua descrição.

```sh
uv run python -m unittest
```

Na bilheteria, os testes cobrem a cota por conta, a revisão por rede, a verificação de titular, a transferência nominal, a portaria, as credenciais e as sessões da web. Na simulação, conferem os cenários, a validação das propostas dos agentes, a CLI e rodadas conectadas com agentes roteirizados no lugar do modelo. O GitHub Actions executa a suíte no Linux e no Windows a cada push e pull request, mede a cobertura e confere se a bilheteria inicia em modo demonstração.

<a id="análise-dos-resultados"></a>

## 📊 4. Resultados e evidências

O [relatório por rodada](evidence/relatorio.md) consolida as exportações, com linha do tempo, distribuição, atrito e gasto fictício.

### 4.1 Execuções de referência

As duas execuções tiveram quatro rodadas conectadas, D2 inicial, semente 42 e 16 ingressos a R$ 25,00. Cada uma emitiu 13 ingressos em seis pedidos. Os rótulos sintéticos distinguem demanda coordenada de demanda legítima na avaliação. [Definições e denominadores](evidence/README.md#métricas)

| Execução | Ingressos para demanda coordenada | Ingressos para demanda legítima | Pedidos legítimos retidos | Revisões revertidas | Verificações exigidas |
| --- | ---: | ---: | ---: | ---: | ---: |
| [Demanda concentrada](evidence/demanda-concentrada.json) | 7/13 | 6/13 | 0/2 | 0/0 (sem amostra) | 0/6 |
| [Rede compartilhada](evidence/rede-compartilhada.json) | 3/13 | 10/13 | 1/5 | 1/1 | 0/6 |

Na **demanda concentrada** (`3fea195ce24b4c2bb68163a85a4dd845`), o Revendedor comprou três ingressos na rodada 1. O Defensor observou três dos nove ingressos confirmados com o maior comprador e uma fila de revisão vazia. Citou a concentração para passar de D2 para D1. Na rodada 2, o Revendedor recebeu a regra D1 na observação e o checkout confirmou um pedido de duas unidades sob essa regra, reduzindo o estoque de sete para cinco.

Na **rede compartilhada** (`a10dab4df3be4fce904b363a51a913b0`), um comprador legítimo teve o pedido retido na rodada 1 e precisou contestar para obter a confirmação. O Defensor citou a contestação aprovada ao manter D2. As três rodadas seguintes aplicaram D2. O registro confirma a retenção e a aprovação. A duração de espera fica em aberto.

Nos dois casos, a compra inicial do Revendedor consumiu seu orçamento e contribuiu para os desfechos observados pelo Defensor. A escolha do Defensor alterou ou preservou a regra apresentada ao Revendedor e aplicada no checkout seguinte. O Revendedor passou a aguardar ao observar orçamento zero. Assim, o efeito registrado da escolha defensiva está na regra da rodada seguinte, e a mudança de decisão de compra tem como causa registrada o orçamento.

<a id="comparação-com-margem-de-compra"></a>

### 4.2 Comparação com margem de compra

O cenário **Demanda em várias rodadas** permite observar o Revendedor com margem para comprar mesmo após a primeira compra. Fixamos semente, orçamento, estoque, cota e chegadas de fundo. Nos dois pares de aberturas D1 × D3, o Revendedor tinha margem para duas unidades e comprou duas em todas as tentativas. Os sinais de estoque e demanda apareceram sob as duas políticas. D3 acrescentou a verificação de titular aos pedidos, todos confirmados depois dessa etapa. A diferença observada ficou no percurso do pedido, com a mesma quantidade escolhida e obtida. [Protocolo e registros por rodada](evidence/comparacao-politicas/README.md)

Na venda conectada, o Defensor manteve D3 após observar a primeira rodada. O Revendedor voltou com R$ 50,00 e margem para mais duas unidades. Ao propor essa segunda compra, passou a citar o desfecho do próprio pedido (`order_outcome`), que havia sido confirmado após verificação. A justificativa menciona a confirmação, o estoque e o orçamento. Após o checkout da rodada 2, o Defensor citou a concentração de quatro dos sete ingressos confirmados em um participante e manteve D3.

Nas rodadas 3 e 4, a venda manteve D3. O Revendedor, já com quatro ingressos e orçamento zero, aguardou enquanto os pedidos de fundo continuaram. A política do Defensor definiu a exigência no checkout seguinte. O desfecho do primeiro pedido apareceu na justificativa da segunda compra, com repetição da ação e da quantidade. O efeito de uma **troca** de política sobre uma escolha do Revendedor com margem positiva segue em aberto neste experimento. A mudança D2 → D1 da demanda concentrada continua sendo um exemplo de adaptação do Defensor. [Venda conectada completa](evidence/comparacao-politicas/rodadas-conectadas.json)

<a id="avaliação-com-cinco-sementes"></a>

### 4.3 Avaliação com cinco sementes

A comparação com D1 e D3 fixas repetiu as sementes 11, 23, 42, 71 e 97 e usou duas rodadas por configuração. Nos dez pares com margem positiva, o Revendedor comprou duas unidades sob as duas políticas. Em D3, todos os 15 pedidos legítimos precisaram de verificação. Em D1, nenhum dos 15 passou por essa etapa. A demanda coordenada recebeu 20 de 35 ingressos por configuração. [Protocolo e análise](evidence/cinco-sementes/README.md) · [Todos os pares e métricas](evidence/cinco-sementes/resultados.md)

Na venda com dois agentes da semente 23, o Defensor escolheu D2 ao observar a concentração na segunda rodada. Na terceira, o Revendedor citou a troca D3 → D2 com margem de dois e voltou a comprar duas unidades. O pedido foi confirmado diretamente, após uma compra anterior que havia exigido verificação. Essa cadeia mostra que a ação do Defensor alterou o desfecho observado e o sinal usado pelo Revendedor. Na transição registrada, a ação e a quantidade da compra permaneceram iguais. [Histórico da semente 23](evidence/cinco-sementes/registros/dois-agentes-23.json)

<a id="conferência-da-bilheteria-web"></a>

### 4.4 Conferência da bilheteria web

O roteiro de demonstração foi conferido com uma base vazia. Após a reaplicação dos exemplos e o reinício do servidor, permaneceram os saldos, a decisão sobre a contestação, o repasse, a entrada e o relógio simulado. Em uma base de demonstração da primeira versão, a migração do esquema 5 para o 10 preservou o evento, o pedido e os códigos dos ingressos.

No modo real, a conferência local em HTTPS cobriu cadastro, login, permissões, IP observado no checkout e conferência de titular com dados de exemplo. O Edge leu o QR da carteira com câmera virtual. A portaria recusou o segundo uso e a carteira mostrou a entrada registrada. A conferência física entre aparelhos ainda está pendente. A bilheteria foi executada nos dois modos com `GROQ_API_KEY` ausente do ambiente.

<a id="relação-com-o-trabalho-1"></a>

## 🔗 5. Relação com o Trabalho 1

### 5.1 Estratégias observadas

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
| D4 · Ingresso nominal | Funções de apoio da bilheteria após a compra | Titularidade, repasse oficial e portaria com QR rotativo são demonstrados na interface. As rodadas do Defensor selecionam D1–D3. [Transferência](#transferência-de-ingressos-na-interface-web) · [Portaria](#qr-de-entrada-e-portaria-web) |

### 5.2 Interpretação à luz do T1

Na matriz ordinal do T1, quando o Revendedor opera com uma conta (A1), o Defensor prefere D1 a D3, com posições 8 e 5, respectivamente. A direção é compatível com o diagnóstico D1 × D3 desta implementação. Nos dois pares de aberturas, o Revendedor obteve dois ingressos por venda em ambas as políticas. Entre os compradores legítimos, D1 exigiu verificação em 0 de 4 pedidos e D3, em 4 de 4. Todos os pedidos terminaram confirmados. A diferença registrada é uma etapa a mais no checkout. Os valores 8 e 5 exprimem a ordem de preferência do T1. A comparação usa as contagens de ingressos e etapas observadas. [Matriz do T1](trabalho-1.md#modelo-estatico) · [Diagnóstico de abertura](evidence/comparacao-politicas/README.md#diagnóstico-de-abertura)

O T1 espera que a revisão por rede ajude a limitar a concentração ao custo de reter algumas compras legítimas. A execução de rede compartilhada mostrou esse atrito quando um de cinco pedidos legítimos passou por revisão e foi confirmado após contestação. A eficácia de D2 sobre a demanda coordenada permanece em aberto nesse cenário. [Evidência de rede compartilhada](evidence/rede-compartilhada.json)

O T1 e o feedback do professor destacam que D2 e D3 têm a mesma utilidade ordinal ilustrativa `(5, 2)` contra A4, a compra coordenada por intermediários reais. A previsão é que a verificação documental acrescente atrito a compradores legítimos, enquanto intermediários com identidades válidas continuem conseguindo comprar. A conferência manual da bilheteria mostrou os mesmos sete ingressos em três pedidos sob D2 e D3, com zero e três verificações, respectivamente. A comparação com agentes também registra a etapa de verificação, com uma única conta no papel de Revendedor. O efeito de D3 sobre A4 permanece uma hipótese. As frações da tabela medem desfechos dessas vendas. Os números da matriz do T1 representam preferências entre estratégias. [Conferência manual](#comparar-d2-e-d3) · [Matriz do T1](trabalho-1.md#modelo-estatico)

D4 trata o uso e o repasse depois da compra. Na bilheteria, o ingresso pertence à conta verificada do titular atual. O repasse oficial muda a titularidade, é registrado, ocorre pelo valor de face e é limitado a um por ingresso. A portaria verifica o QR assinado, com janela próxima ao evento, validade curta e uso único. Como apontado no feedback, acordos externos continuam fora do alcance da plataforma. A implementação vincula o ingresso à conta e deixa em aberto o efeito de um vínculo a dispositivo. D4 está disponível no roteiro da bilheteria e seu efeito sobre a revenda permanece sem medida nas rodadas dos agentes.

<a id="limitações-e-melhoria"></a>

## ⚠️ 6. Limitações e melhorias

Na comparação inicial entre demanda concentrada e rede compartilhada, há uma execução por cenário, e a composição da demanda varia junto com o compartilhamento de rede. Na comparação complementar, há duas aberturas por política, com estoque e orçamentos fixos, chegadas predeterminadas e verificação de titular, revisão e pagamento simulados. A amostra descreve o que ocorreu nessas vendas. A influência da verificação sobre compradores com outros orçamentos ou condições continua em aberto.

Na referência de rede compartilhada, a aprovação da primeira contestação continuou aparecendo no indicador acumulado até a rodada 4. O painel das novas execuções agora distingue o recorte da rodada do total da venda. Uma comparação entre as duas versões da observação poderia medir se essa visibilidade altera a escolha de política.

<a id="uso-de-ia"></a>

## 🤖 7. Uso de IA generativa

O modelo via Groq produziu as propostas e as justificativas públicas dos agentes. As regras da bilheteria e o cálculo das métricas são executados pelo código da aplicação. O ChatGPT/Codex apoiou o planejamento, a implementação, as verificações e a redação da documentação. A análise usa como fonte as decisões e os desfechos registrados nas execuções vinculadas acima.
