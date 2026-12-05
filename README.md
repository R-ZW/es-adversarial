# Engenharia de Software Adversarial - Sistema de compra de ingressos

[![Testes](https://github.com/R-ZW/es-adversarial/actions/workflows/testes.yml/badge.svg)](https://github.com/R-ZW/es-adversarial/actions/workflows/testes.yml)

Análise de uma plataforma hipotética de venda de ingressos para diferentes eventos. O trabalho recorta a compra em um evento de alta demanda e examina como um revendedor pode superar o limite de quatro ingressos por conta, além das respostas da plataforma e seus efeitos sobre compradores legítimos.

## 🆔 Identificação 

> **Nome do sistema:** ``ScalperObliterator3000`` - Aplicativo de compra de ingressos <br>
> **Repositório:** [https://github.com/R-ZW/es-adversarial](https://github.com/R-ZW/es-adversarial)<br>
> **Vídeo de apresentação T1:** [https://youtu.be/FkPnhqetj9w](https://youtu.be/FkPnhqetj9w) <br> 
> **Vídeo de apresentação T2:** a preencher no Trabalho 2. <br>
> **Justificativa:** A venda de ingressos em eventos de alta demanda expõe um conflito concreto entre distribuição justa e aquisição em escala para revenda. O limite por conta pode ser contornado com múltiplas contas; verificações adicionais provocam novas adaptações do revendedor e podem dificultar compras legítimas. O recorte permite analisar esse ciclo e é viável para uma implementação simulada no Trabalho 2. 

### 👥 Integrantes:

| Username do GitHub         | Nome Completo                         | Matrícula   |
|----------------------------|---------------------------------------|-------------|
| ```INARI18```              | Beatriz Roland Machado                | 2310101585  |
| ```CristhianKapelinski```  | Cristhian Eduardo Kapelinski de Avila | 2310100609  |
| ```guimsk```               | Guilherme Muller Schweitzer Klauberg  | 2310101588  |
| ```chicosbg```             | Luis Francisco Brum Gomes             | 2310100558  |
| ```R-ZW```                 | Reinaldo Zimmer Wendt                 | 2310100642  |

---

## Trabalho 2 — Protótipo com agentes

Dois agentes compartilham o checkout de uma venda fictícia. O Revendedor decide se compra ou aguarda. O Defensor observa os desfechos e escolhe a política que valerá na próxima rodada. A bilheteria web permite operar a plataforma e acompanhar a simulação.

- [Iniciar a bilheteria e carregar os exemplos](#bilheteria-web)
- [Executar os agentes pela CLI ou pelo painel](#agentes)
- [Arquitetura, reprodução e análise dos resultados](docs/trabalho-2.md)
- [Execuções de referência e cálculo das métricas](docs/evidence/README.md)
- [Roteiro da demonstração e registros por rodada](docs/demonstracao.md)
- [Relatório por rodada a partir das exportações](docs/evidence/relatorio.md)
- [Contribuições e registros no Git](docs/contribuicoes.md)
- [Relatório do Trabalho 1](docs/trabalho-1.md)
- [Executar os testes automatizados](#testes-automatizados)

---

## Ambiente de desenvolvimento

Execute os comandos na raiz do repositório, com Python 3.12 e uv. A bilheteria web é a interface principal e funciona sem chave Groq nos dois modos.

### Bilheteria web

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

### Acesso à bilheteria web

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

### Eventos e compras na interface web

Em **Administração**, cadastre um evento e clique em **Abrir venda** no cartão correspondente. Entre como comprador, abra o **Catálogo** e clique em **Comprar ingressos**. Escolha a quantidade, use **Revisar pedido** e confira o preço, o estoque disponível, a cota e o total antes de confirmar o pagamento simulado. A confirmação abre o resultado em **Meus pedidos**. Uma compra confirmada emite os ingressos em **Meus ingressos**. O pedido pode ser consultado novamente após atualizar a página ou reabrir a interface.

**Pagamentos.** Compras e transferências usam pagamento simulado nos modos real e demonstração. O total da compra e o valor de face da transferência são valores do protótipo. A integração com um provedor de pagamento e a movimentação de dinheiro ficam fora do escopo da entrega.

### Revisão por rede na interface web

Em **Administração**, use **Ativar revisão por rede** no cartão de uma venda. Em demonstração, essa opção já vem ativa em **Festival de Rua · Demo D2**. Confirme um pedido de uma unidade com cada uma de duas contas distintas na mesma venda, usando o mesmo valor em **Rede fictícia**, como `rede-praca`. Confirme os pedidos com até 60 segundos de diferença no relógio da venda. O segundo pedido deve ficar em análise e o comprador pode contestá-lo em **Meus pedidos**. Em **Administração → Fila de revisão**, abra o pedido, consulte o sinal, a tentativa relacionada e a contestação, e registre a decisão com justificativa. Uma aprovação confere novamente a cota e o saldo. O pedido em análise fica sem reserva de estoque.

No modo real, a aplicação registra o IP observado pelo servidor na confirmação do pedido. Sem proxy configurado, o IP vem da conexão e cabeçalhos de encaminhamento são ignorados. Atrás de um proxy que define esses cabeçalhos a partir da conexão, informe seu endereço ou sua rede com `--trusted-proxy IP_OU_CIDR`. A opção pode ser repetida. O sinal aparece no detalhe administrativo da revisão. [Configuração de proxies no Uvicorn](https://uvicorn.dev/deployment/#proxies-and-forwarded-headers)

### Verificação de titular na interface web

Use **Ativar verificação de titular** no cartão da venda em **Administração**. O checkout reserva os ingressos por **60 segundos** quando o pedido passa pelas verificações iniciais de saldo e cota. Depois de vincular ou conferir o titular, a aplicação recalcula a cota e aplica a revisão por rede, se estava ativa no envio. Falha, expiração e passagem para revisão liberam a reserva. O cartão da venda mostra quantidades disponíveis, reservadas, vendidas e quantos pedidos chegaram à verificação.

No modo demonstração, use a venda **Festival de Rua · Demo D3** e mantenha os valores padrão de **Rede fictícia** para que cada conta use uma rede própria. Confirme quatro unidades com Ana e verifique com `titular-ana`. Faça outro pedido com Bruno e conclua com o mesmo código para conferir a recusa pela cota compartilhada. Use `titular-lia` em um pedido de Lia para conferir outro titular. **Simular falha** encerra a verificação. Para conferir a expiração, deixe um pedido aguardando, use **Administração → Relógio de demonstração → Avançar 60 segundos** e reabra o pedido. O relógio fica parado entre avanços e persiste na base de demonstração.

No modo real, a conferência é presencial. O comprador mostra a tela do pedido e um documento oficial com foto e CPF. Com a reserva vigente, o administrador abre **Administração → Verificações de titular**, localiza aquela conta e aquele pedido, compara a pessoa com a foto do documento e informa o CPF apresentado. Marque a confirmação da conferência para concluir. Use **Recusar verificação** quando a conferência falhar. O sistema valida os dígitos e guarda um vínculo pseudonimizado do documento, o resultado, o pedido, o horário e a conta do administrador. O CPF completo e imagens do documento ficam fora do banco. A prova de identidade depende da conferência presencial, sem consulta a um serviço externo.

### Transferência de ingressos na interface web

Em **Administração**, ative **Ingressos nominais** no cartão de uma venda com verificação de titular ativa. Em demonstração, use **Festival de Rua · Demo D3** e conclua um pedido de Lia com `titular-lia` e outro de Noel com `titular-noel`. Mantenha a rede fictícia padrão de cada conta. Na carteira de Lia, clique em **Transferir ingresso**, selecione Noel e revise o evento, o destinatário e o valor de face antes de confirmar.

O mesmo ingresso passa à carteira do destinatário, e o pedido original mostra a troca de titularidade. O limite é de um repasse por ingresso. O repasse exige outro titular verificado e o ingresso precisa estar disponível para uso. No modo real, ambos os titulares precisam ter passado pela conferência documental. **Administração → Transferências** mostra evento, ingresso, origem, destino, valor e horário. Reenviar a confirmação recupera a transferência registrada.

### QR de entrada e portaria web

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

### Roteiro de demonstração na web

Para repetir este roteiro desde o início, use um diretório de dados vazio.

```powershell
uv run python src/web.py --mode demo --data-dir tmp/roteiro-web
```

No [catálogo local](http://127.0.0.1:8000), clique em **Carregar exemplos** e use **Selecionar perfil** para alternar entre as quatro contas fictícias e a administração. A carga abre as vendas **Festival de Rua · Demo D2** e **Demo D3**, ambas com 16 ingressos a R$ 25,00 e cota de quatro. D2 aplica revisão por rede e D3 acrescenta verificação de titular. O relógio fica parado entre os controles de avanço. Use perfis separados do navegador se quiser manter abertas a carteira e a administração.

#### Comparar D2 e D3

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

#### Revisar uma compra em rede compartilhada

Com o relógio no mesmo instante das compras anteriores, faça um pedido de um ingresso na venda D2 com **Bruno (`@demo-bruno`)** e a rede `rede-praca`. O pedido de Ana na mesma rede deve aparecer como tentativa relacionada. Em **Meus pedidos**, abra o pedido de Bruno e envie uma contestação. Em **Administração → Fila de revisão**, confira o sinal e a mensagem, preencha uma justificativa e aprove. O ingresso deve aparecer na carteira de Bruno. O relógio de demonstração fica parado entre ações até que você use um dos controles.

#### Transferir e validar um ingresso

Em **Administração**, ative **Ingressos nominais** no cartão da venda D3. Na carteira de Lia, escolha um dos ingressos de D3 e use **Transferir ingresso** para repassá-lo a Noel. Em **Administração → Transferências**, confira o evento, as contas de origem e destino, o horário e o valor de face de R$ 25,00. A finalidade do repasse permanece desconhecida para a plataforma.

Em **Administração → Abrir Portaria**, selecione D3 como **Evento de referência** e clique em **Ir à abertura da janela**. Como Noel, abra **Meus ingressos → QR de entrada** no ingresso recebido e copie o texto sob a imagem. Na portaria, selecione Noel, cole o texto e clique em **Validar entrada**. Confira a entrada registrada, reenvie o mesmo código e confira a recusa por uso anterior.

#### Reabrir a demonstração

Clique novamente em **Carregar exemplos** no catálogo. A aplicação deve informar que os exemplos já estão disponíveis. Encerre o servidor e execute o mesmo comando com o mesmo diretório de dados. Confira a decisão de Bruno, o repasse para Noel e a entrada registrada na carteira. Os cartões devem conservar oito ingressos disponíveis em D2 e nove em D3.

### Conferência da bilheteria web

O roteiro de demonstração foi conferido com uma base vazia. Após a reaplicação dos exemplos e o reinício do servidor, permaneceram os saldos, a decisão sobre a contestação, o repasse, a entrada e o relógio simulado. Em uma base de demonstração da primeira versão, a migração do esquema 5 para o 10 preservou o evento, o pedido e os códigos dos ingressos.

No modo real, a conferência local em HTTPS cobriu cadastro, login, permissões, IP observado no checkout e conferência de titular com dados de exemplo. O Edge leu o QR da carteira com câmera virtual. A portaria recusou o segundo uso e a carteira mostrou a entrada registrada. A conferência física entre aparelhos ainda está pendente. A bilheteria foi executada nos dois modos com `GROQ_API_KEY` ausente do ambiente.

### Bases anteriores

O servidor aplica as migrações SQLite na abertura. Para conferir uma base anterior em separado, encerre o aplicativo que a usa, copie o banco e inicie a web apontando para a cópia. Em demonstração, use o nome `ticketing-demo.sqlite3`. Em modo real, use `ticketing.sqlite3` e vincule a senha do comprador preexistente com `--link-buyer` no mesmo diretório de dados.

```powershell
New-Item -ItemType Directory -Force tmp/copia-bilheteria
Copy-Item tmp/ticketing-demo.sqlite3 tmp/copia-bilheteria/
uv run python src/web.py --mode demo --data-dir tmp/copia-bilheteria
```

Confira os eventos no catálogo, os pedidos no histórico e os códigos dos ingressos na carteira. Se houver no modo real um pedido antigo com reserva ainda vigente e verificação fictícia pendente, aguarde a expiração indicada no pedido e faça uma nova compra para passar pela conferência presencial.

### Testes automatizados

A suíte usa o `unittest` da biblioteca padrão e funciona sem chave Groq. Execute o comando abaixo na raiz do repositório. Acrescente `-v` para listar cada teste com a sua descrição.

```sh
uv run python -m unittest
```

Na bilheteria, os testes cobrem a cota por conta, a revisão por rede, a verificação de titular, a transferência nominal, a portaria, as credenciais e as sessões da web. Na simulação, conferem os cenários, a validação das propostas dos agentes, a CLI e rodadas conectadas com agentes roteirizados no lugar do modelo. O GitHub Actions executa a suíte no Linux e no Windows a cada push e pull request, mede a cobertura e confere se a bilheteria inicia em modo demonstração.

### Agentes

Use a CLI para conduzir o experimento em uma venda isolada. Carregue os exemplos pela bilheteria web em modo demonstração e use `list-events` para obter o ID do evento. Para avançar rodadas, preencha `GROQ_API_KEY` no `.env`. Os comandos de listagem e histórico funcionam sem a chave. O repositório inclui um [modelo de configuração](.env.example).

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO_AQUI'
uv run python src/main.py start --event $evento --scenario shared_network --policy D2 --rounds 4 --steps 1
$execucao = 'COLE_O_ID_DA_EXECUCAO_AQUI'
uv run python src/main.py history $execucao
uv run python src/main.py resume $execucao
uv run python src/main.py history $execucao --json
```

`--steps 1` permite parar após uma rodada completa. Se o provedor ficar indisponível durante uma rodada, a CLI informa o papel que ficou sem decisão. Após corrigir a configuração, use `resume` com o mesmo ID. O histórico JSON mostra a fase salva, a política vigente, as observações dos agentes, os pedidos, o saldo final e a política seguinte. Os arquivos ficam em `tmp/experiments` por padrão. Use `--data-dir` antes do subcomando para escolher outro catálogo de demonstração e `--runs-dir` para escolher outro local para as execuções.

O cenário **Demanda em várias rodadas** (`sustained_demand`) distribui a demanda da mesma conta fictícia por mais de uma proposta. Veja [como conferir a margem de compra na rodada 2](docs/trabalho-2.md#conferir-a-margem-de-compra-na-rodada-2).

O cenário **Demanda em seis rodadas** (`six_round_demand`) mantém a opção de compra até a sexta rodada, mesmo após cinco compras pela quantidade máxima. [Configuração e conferência por rodada](docs/trabalho-2.md#conferir-a-margem-em-seis-rodadas)

Use `--control defender` para manter a política inicial ou `--control buyer` para usar a regra fixa de compra. O padrão executa os dois agentes. [Comparar os modos](docs/trabalho-2.md#comparar-os-modos-de-decisão)

O relógio lógico avança 30 segundos entre rodadas. A semente ordena as chegadas fictícias, e o par de compradores da rede compartilhada entra na mesma rodada. O controlador registra a proposta do Revendedor e processa as chegadas predefinidas antes de enviar ao checkout a compra proposta pelo agente. Quando o checkout exige verificação, o controlador conclui a conferência fictícia. Pedidos em revisão recebem uma contestação sintética e seguem a decisão de aprovação com revalidação de cota e saldo. O Defensor só propõe a política dos pedidos seguintes após observar esses resultados. Cada agente recebe o contexto da última chamada da sua sessão e consulta a observação atual. Os registros das rodadas ficam disponíveis para reabertura.

#### Acompanhar a simulação na web

Inicie a bilheteria em demonstração e selecione **Administração → Simulação**. O painel e a CLI usam `tmp/experiments` por padrão. Se usou outro diretório na CLI, inicie a web com o mesmo `--runs-dir`.

```powershell
uv run python src/web.py --mode demo
```

- **Abrir execução salva.** Cole o ID exibido pela CLI. A consulta funciona sem chave Groq. Use as abas de rodada para conferir a política e o estoque herdados, a observação e a decisão de cada agente. Quando o sinal cita um pedido, o link abre o registro correspondente em **Avaliação da rodada**. Os rótulos de coordenação e legitimidade aparecem nessa área.
- **Criar e avançar.** Carregue os exemplos no catálogo, escolha um evento, cenário, política inicial, semente, estoque e número de rodadas. Crie a execução e use **Avançar rodada 1** com `GROQ_API_KEY` configurada. O botão avança um ciclo de cada vez. Se a decisão de um agente ficar pendente, o painel mostra a fase guardada e oferece **Retomar rodada**.
- **Conferir persistência.** Depois de avançar, atualize a página e compare os contadores de rodadas concluídas e pedidos registrados. O mesmo ID abre o histórico na CLI com `uv run python src/main.py history ID_DA_EXECUCAO`.

#### Exportar evidências da execução

Use o ID exibido pela CLI ou pelo painel. A exportação lê o histórico já gravado e funciona sem a chave Groq.

```powershell
uv run python src/main.py export ID_DA_EXECUCAO --output tmp/evidencia.json
```

O JSON reúne a configuração, os modelos, as observações por papel, as decisões e os desfechos. `outcome_metrics` separa ingressos, revisões, verificações, recusas e pagamento fictício no total da execução e por rodada concluída. `metrics` mantém as medidas do esquema anterior. `policy_changes` mostra quando a venda aplicou a decisão do Defensor, e `buyer_changes` mostra alterações na ação ou quantidade proposta. [Registros de referência e fórmulas](docs/evidence/README.md)

#### Inspecionar sessões e observações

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

root = Path("tmp/etapa-10")
catalog = SQLiteTicketingRepository(root / "catalogo-exemplo.sqlite3")
catalog.initialize()
catalog.load_demo_data()
sales = SalesService(catalog)
source = sales.list_events()[0]
for scenario in Scenario:
    session = create_session(source.event, ExperimentConfig(scenario, 42), root)
    session = load_session(root, session.id)
    print(scenario, session.sale_id, session.repository.database_path)
    print(asdict(observe_buyer(session)))
    print(asdict(observe_defender(session)))
print("Venda de referencia", sales.list_events()[0].sale)
'@ | uv run python -
```

Confira dois caminhos SQLite e dois IDs de venda diferentes, saldo inicial de 16 e histórico vazio em cada execução. A venda de referência deve continuar com seu próprio ID e saldo. A ficha `session.json`, ao lado de cada banco da execução, contém a semente e os rótulos para inspeção pelo avaliador.

#### Conferir a decisão do Revendedor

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
session = create_session(event, config, Path("tmp/etapa-11"))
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

#### Conferir a proposta do Defensor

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
root = Path("tmp/etapa-12")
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
