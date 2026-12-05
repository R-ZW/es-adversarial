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
- [Executar os testes automatizados](#testes-automatizados)
- [Relatório do Trabalho 1](#sumário)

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

## Sumário

### 1. [📋 Descrição do sistema adversarial](#descricao-do-sistema)
### 2. [♟️ Modelo estratégico estático](#modelo-estatico)
### 3. [🔀 Modelo estratégico dinâmico](#modelo-dinamico)
### 4. [⚠️ Ameaças e riscos](#ameacas-e-riscos)
### 5. [🏁 Conclusão](#conclusao)
### 6. [📚 Referências](#referencias)
### 7. [🤖 Uso de IA generativa](#uso-de-ia)

---

<a id="descricao-do-sistema"></a>

## 📋 1. Descrição do sistema adversarial

### 1.1 Sistema e recorte da interação

O ``ScalperObliterator3000`` é uma plataforma hipotética de venda online de ingressos para diferentes eventos. Pessoas interessadas podem criar uma conta, consultar a disponibilidade, selecionar ingressos e concluir uma compra. Após a confirmação, a plataforma emite ingressos digitais. Para esta análise, consideramos **a venda de ingressos de um evento específico de alta demanda**, com quantidade limitada de ingressos e sem assentos numerados. Nesse evento, a regra inicial permite comprar **até quatro ingressos por conta**, com a intenção de distribuir as oportunidades de compra entre mais pessoas.

O recorte deste trabalho é a **aquisição de ingressos acima desse limite por um mesmo interessado**, que pode controlar ou coordenar várias contas para reunir ingressos destinados à revenda. Analisaremos como a plataforma decide aceitar, limitar ou submeter compras a verificações adicionais, quais respostas o interessado consegue observar, e como ambos podem ajustar suas decisões nas tentativas seguintes. Compradores legítimos também participam desse cenário, pois medidas contra compras coordenadas podem dificultar o acesso de pessoas que seguem as regras.

A análise se concentra no processo de compra, da criação ou utilização de uma conta até a emissão do ingresso. A revenda fora da plataforma, o processamento real de pagamentos e a operação de entrada no evento não serão modelados como fluxos principais. A validação do ingresso na entrada poderá ser considerada como controle posterior, caso ajude a avaliar os efeitos e limites das defesas adotadas durante a compra.

> - **Sistema:** plataforma de venda de ingressos para diferentes eventos.
> - **Recorte:** compra em um evento de alta demanda, limitada a quatro ingressos por conta.
> - **Conflito:** um revendedor coordena contas para superar o limite, a plataforma busca preservar o acesso dos compradores legítimos.

### 1.2 Atores, objetivos e capacidades

Consideramos três papéis na interação. Para a análise estratégica, **a plataforma e seu administrador formam o lado defensor**: o software aplica as regras de compra, enquanto o administrador da plataforma define e ajusta essas regras. Essa distinção será mantida no diagrama de contexto.

| Ator | Objetivo | Ações ou capacidades | Informações observáveis | Restrições ou custos |
| --- | --- | --- | --- | --- |
| **Comprador legítimo** | Comprar até quatro ingressos para si e seus acompanhantes, sem impedimentos indevidos. | Criar e acessar uma conta; consultar disponibilidade; selecionar e comprar ingressos; cumprir verificações solicitadas. | Preço e disponibilidade exibidos; limite informado; pedidos de verificação; confirmação ou recusa da compra. | Preço dos ingressos; tempo de espera; estoque limitado; esforço e possível exposição de dados nas verificações. |
| **Revendedor** | Obter mais de quatro ingressos para o mesmo evento, reunindo-os para revenda. | Criar ou controlar várias contas; coordenar compras por outras pessoas; variar a origem das conexões; repetir tentativas após recusas. | Regras divulgadas; disponibilidade; solicitações de verificação; aceitação, limitação ou recusa das compras. Não conhece diretamente os critérios internos de detecção. | Capital para comprar ingressos; tempo e custo para manter contas, conexões e intermediários; estoque limitado; risco de bloqueio ou recusa. |
| **Plataforma e administrador** | Distribuir os ingressos conforme as regras do evento e manter a compra acessível aos usuários legítimos. | Definir limites; registrar tentativas; relacionar sinais de contas e conexões; solicitar verificações; aceitar ou recusar compras; ajustar controles. | Cadastros, tentativas e resultados de compra; endereços de rede utilizados; resultados das verificações; estoque. Não observa com certeza quem controla cada conta. | Custo operacional das verificações; necessidade de tratar dados pessoais; risco de barrar compradores legítimos ou permitir compras coordenadas. |

### 1.3 Regras e pressupostos

A propriedade a preservar é a **distribuição justa do estoque de ingressos**, sem impor obstáculos desproporcionais aos compradores legítimos. A **regra inicial** limita a quatro o total de ingressos comprados por uma mesma conta para o evento analisado, somando compras anteriores dessa conta. Ela não identifica, por si só, quem controla contas diferentes ou quem receberá os ingressos.

Também devem ser preservados o **acesso dos compradores legítimos**, a **confiança na titularidade dos ingressos**, a **eficácia dos controles**, a **privacidade dos dados pessoais** e a **disponibilidade da venda**. Essas propriedades orientam a análise dos efeitos colaterais e das respostas às ameaças.

Para reconhecer compras possivelmente relacionadas, a plataforma pode observar **conta utilizada, horário das tentativas, quantidade solicitada e endereço IP**. Nas rodadas seguintes, o administrador pode usar esses sinais para solicitar verificações adicionais, inclusive de identidade. Esses dados são **indícios**, não provas de que duas compras pertencem à mesma pessoa; o limite por conta é o único controle obrigatório no cenário inicial.

P1 sustenta a regra inicial; P2, P3 e P5 sustentam os controles acrescentados nas rodadas seguintes. P4 se aplica às respostas da plataforma em todas as rodadas.

| ID | Pressuposto | Como pode falhar | Consequência para o sistema |
| --- | --- | --- | --- |
| **P1** | Cada interessado usa uma única conta para comprar ingressos do evento. | Um revendedor cria ou controla várias contas e compra até quatro ingressos em cada uma. | O limite é respeitado em cada conta, mas um mesmo interessado acumula mais de quatro ingressos. |
| **P2** | O endereço IP ajuda a reconhecer compras coordenadas sem confundir compradores diferentes. | O revendedor muda de rede ou usa VPN; compradores legítimos compartilham uma rede doméstica ou pública. | Compras relacionadas podem passar despercebidas, enquanto compras legítimas podem ser sinalizadas. |
| **P3** | Verificar a identidade de cada comprador impede que uma pessoa concentre os ingressos. | O revendedor recruta pessoas reais para comprar até quatro ingressos cada uma e repassá-los depois. | As identidades são distintas e válidas, mas os ingressos continuam concentrados pelo mesmo interessado. |
| **P4** | As respostas informam o resultado da compra sem expor os critérios internos de detecção. | Mensagens diferentes permitem comparar tentativas e inferir quais sinais provocaram retenções ou recusas. | O revendedor aprende como contornar os controles com menos tentativas. |
| **P5** | O vínculo do ingresso ao aplicativo do titular e a transferência oficial dão à plataforma controle suficiente para conter o repasse para revenda. | Um repasse permitido pela plataforma pode estar associado a um acordo externo, ou a compra pode ser coordenada já em nome do destinatário final. | A plataforma consegue acompanhar a troca oficial de titularidade, mas o ingresso ainda pode ser negociado fora dela. |

> - **Regra inicial:** até quatro ingressos por conta no evento analisado.
> - **Sinais possíveis:** conta, horário, quantidade, IP e, se exigida, identidade verificada.
> - **Limite dos controles:** contas, redes e identidades distintas não garantem compradores independentes.

### 1.4 Diagrama de contexto

O diagrama de contexto segue o [modelo C4](https://c4model.com/diagrams/system-context) e foi definido em [Structurizr DSL](https://docs.structurizr.com/dsl/cookbook/system-context-view/): o **ScalperObliterator3000** é o sistema em análise; comprador legítimo, revendedor e administrador são pessoas que interagem com ele. O serviço de pagamento aparece apenas como dependência externa da compra, sem detalhar seu processamento. A verificação de identidade é uma integração **eventual**, acionada somente se esse controle for adotado em uma rodada posterior.

![Diagrama C4 de contexto do ScalperObliterator3000](docs/diagramas/contexto.png)

[Arquivo-fonte editável do diagrama em Structurizr DSL](docs/diagramas/src/contexto.dsl).

### 1.5 Por que a interação é adversarial

A interação é adversarial porque o revendedor tenta **deliberadamente contornar o limite de quatro ingressos por conta** para concentrar ingressos e revendê-los, enquanto a plataforma busca distribuí-los de forma justa sem prejudicar compradores legítimos. Ao observar compras aceitas, recusas ou pedidos de verificação, o revendedor pode mudar de conta, rede ou comprador intermediário; a plataforma, por sua vez, observa as tentativas e ajusta seus controles. Portanto, o conflito não decorre de um erro isolado: os participantes têm objetivos diferentes e adaptam suas decisões às respostas um do outro.

<a id="modelo-estatico"></a>

## ♟️ 2. Modelo estratégico estático

### 2.1 Jogadores, informação e recorte

O modelo estático fixa uma única janela de venda do evento de alta demanda e analisa uma decisão simultânea entre dois jogadores: o revendedor e o defensor (plataforma e administrador, conforme a seção 1.2). Cada um escolhe sua estratégia sem observar a escolha do outro. Há também incerteza sobre a interação: a plataforma não sabe com certeza quem controla cada conta (P1 a P3), e o revendedor não conhece os critérios internos de detecção.

O comprador legítimo não é jogador estratégico, porque segue as regras e não adapta seu comportamento ao conflito. Seus custos entram na utilidade do defensor como atrito: demora, recusas indevidas e exposição de dados.

### 2.2 Estratégias

As estratégias são alternativas simultâneas para uma única janela de venda; portanto, não representam literalmente cada etapa temporal da seção 3. A1 e D1 descrevem as opções de referência (compra dentro da cota e controle básico). A tentativa inicial de exceder a cota, na rodada 1, serve para confirmar a aplicação da regra pública e não é uma estratégia adicional da matriz. As adaptações das rodadas seguintes são representadas pelas alternativas A2–A4 e D2–D4.

| Jogador | ID | Estratégia | Descrição |
| --- | --- | --- | --- |
| Revendedor | A1 | Conta única | Compra até quatro ingressos em uma conta, sem contornar a regra. |
| Revendedor | A2 | Várias contas, mesma rede | Controla várias contas e compra até quatro ingressos em cada uma, a partir da mesma rede. |
| Revendedor | A3 | Várias contas, redes distintas | Como A2, mas distribui as tentativas por redes distintas. |
| Revendedor | A4 | Intermediários reais | Recruta pessoas com identidades válidas para comprar em seus nomes e repassar os ingressos. |
| Defensor | D1 | Limite por conta | Aplica apenas o limite de quatro ingressos por conta. |
| Defensor | D2 | Limite e correlação por IP | Correlaciona contas pelo IP e retém compras suspeitas para revisão. |
| Defensor | D3 | Identidade verificada | Exige identidade verificada para comprar ingressos do evento. |
| Defensor | D4 | Ingressos nominais | Além da identidade, vincula o ingresso digital ao aplicativo do titular. O QR code é disponibilizado perto do evento, muda periodicamente e é conferido na entrada. A transferência oficial muda a titularidade e pode ser limitada e registrada pela plataforma. |

### 2.3 Utilidades

Os payoffs são ordinais, de 0 a 10: servem para comparar preferências, não representam dinheiro nem probabilidades. Em cada par, o primeiro valor é do revendedor e o segundo é do defensor. A ordem de preferência do revendedor considera a possibilidade de revenda, os custos e as perdas; a do defensor considera a distribuição do estoque a compradores legítimos, o atrito e o custo dos controles. Esses fatores orientam uma comparação qualitativa; diferenças entre os números não medem ganhos ou custos.

#### Premissas que sustentam os valores

- **A1:** rende pouco ao revendedor (no máximo quatro ingressos), mas não custa nada nem gera atrito adicional.
- **A2:** é lucrativa contra D1 e barata, mas é contida por D2, D3 e D4.
- **A3:** custa mais que A2 (gestão de redes distintas), escapa da correlação por IP, mas não das defesas baseadas em identidade ou titularidade.
- **A4:** tem custo de recrutamento e repasse. Intermediários com identidades válidas conseguem comprar sob D1, D2 e D3. Sob D4, o repasse de um ingresso já emitido depende da transferência oficial, o que reduz seu retorno esperado.
- **D2:** cria atrito moderado, pois compras legítimas em redes compartilhadas também podem ser retidas.
- **D3:** exige tempo e dados de todos os compradores. Contra A4, o intermediário pode cumprir a verificação com a própria identidade, enquanto o comprador legítimo sofre o atrito adicional no checkout.
- **D4:** acrescenta a dependência do aplicativo perto do evento, restrições à transferência e conferência na entrada. É a defesa mais custosa para compradores legítimos no modelo.

### 2.4 Matriz de payoffs

Cada célula traz **(revendedor, defensor)**. O valor do revendedor em negrito indica sua melhor resposta na coluna; o valor do defensor em negrito indica sua melhor resposta na linha.

| Revendedor \ Defensor | **D1** Limite por conta | **D2** + correlação por IP | **D3** + identidade | **D4** + ingressos nominais |
| :-- | :--: | :--: | :--: | :--: |
| **A1** Conta única | (1, **8**) | (1, 7) | (1, 5) | (1, 4) |
| **A2** Várias contas, mesma rede | (**8**, 2) | (1, **7**) | (0, 5) | (0, 4) |
| **A3** Várias contas, redes distintas | (7, 2) | (**6**, 3) | (1, **5**) | (0, 4) |
| **A4** Intermediários reais | (5, 3) | (5, 2) | (**5**, 2) | (**2**, **4**) |

**Justificativa dos resultados.** A1 rende 1 ao revendedor em qualquer coluna por limitar a compra à cota. A2 rende 8 sob D1, mas cai para 1 ou 0 quando as contas são retidas ou a identidade é exigida. A3 rende menos que A2 contra D1 (7) por custar mais, mantém retorno 6 contra D2 porque redes distintas reduzem a eficácia da correlação, e cai para 1 ou 0 sob D3 e D4. A4 rende 5 contra D1–D3 porque os intermediários têm identidades válidas, mas o custo de recrutamento reduz o retorno; sob D4, o retorno cai para 2 devido à dificuldade de repasse.

As células (A4, D2) e (A4, D3) têm o mesmo resultado ilustrativo, (5, 2). Nesse cenário, pedir a identidade no checkout acrescenta atrito para quem compra legitimamente e pouco muda para o intermediário, que pode concluir a verificação. D4 atua no uso e no repasse do ingresso: a liberação tardia e a rotação do QR code dificultam o uso de uma cópia estática, e a transferência oficial altera o titular autorizado a apresentar o ingresso.

Os payoffs do defensor refletem tanto a parcela de ingressos que permanece acessível a compradores legítimos quanto o atrito dos controles. Por isso, D1 recebe 8 contra A1, mas apenas 2–3 contra estratégias que concentram ingressos; D2 recebe 7 contra A1–A2 e menos contra estratégias que escapam à correlação ou usam intermediários; D3 recebe 5 contra A1–A3 e 2 contra A4; D4 recebe 4 em todas as linhas, representando a contenção adicional da revenda compensada pelo maior custo e atrito para compradores legítimos. Os números são ordinais e ilustrativos, não medições empíricas.

Em (A1, D4), os controles acrescentam atrito mesmo quando a compra respeita a cota, justificando uma preferência inferior a (A1, D1). O valor constante 4 sob D4 é uma simplificação do modelo: não significa que todas as combinações distribuam a mesma quantidade de ingressos aos legítimos.

### 2.5 Análise

**Melhores respostas.** Para cada defesa, as melhores respostas do revendedor são: A2 contra D1, A3 contra D2 e A4 contra D3 ou D4. Para cada estratégia do revendedor, as melhores respostas do defensor são: D1 contra A1, D2 contra A2, D3 contra A3 e D4 contra A4.

A cadeia A2 → D2 → A3 → D3 → A4 → D4 ilustra as adaptações estratégicas das rodadas 2 a 4. A rodada 1 é anterior a essa cadeia: nela, a tentativa de exceder a cota confirma a aplicação da regra por conta e motiva o uso de várias contas.

**Equilíbrio de Nash em estratégias puras.** O único é (A4, D4), com payoffs (2, 4). É a única célula em que ambos estão em melhor resposta, e nenhum tem incentivo a desviar sozinho. Isso coincide com o risco residual da rodada 4: mesmo sob a defesa mais forte, o revendedor ainda prefere recrutar intermediários a desistir.

**Dominância.** A4 domina estritamente A1: seus payoffs contra D1–D4 (5, 5, 5, 2) são maiores que os de A1 (1, 1, 1, 1). Isso não significa que A4 seja estratégia dominante, pois A2 é melhor contra D1 e A3 é melhor contra D2. O revendedor, portanto, não tem uma estratégia dominante entre as quatro opções. O defensor também não tem estratégia dominante: sua melhor resposta depende da escolha do revendedor.

**Custo do equilíbrio para o defensor.** No equilíbrio, o defensor recebe 4, contra 8 em (A1, D1). A defesa mais robusta é a que mais pesa sobre os compradores legítimos, que absorvem o atrito da verificação, das restrições de transferência e da espera na entrada. O defensor não consegue eliminar a concentração; ele só a torna menos lucrativa, ao custo de dificultar a compra honesta.

**Sensibilidade.** O equilíbrio depende do payoff do revendedor em (A4, D4). Se ele cair de 2 para 0, por exemplo devido ao custo dos intermediários ou à dificuldade de repasse, A1 passa a ser preferível a A4 contra D4 e deixa de existir equilíbrio em estratégias puras. Seria então necessário analisar estratégias mistas ou rever o conjunto de estratégias; a ausência de equilíbrio puro, por si só, não implica que os jogadores tenham de alternar de forma determinística.

### 2.6 Decisão central em formato 2 × 2

A decisão central é o recorte **A1/A2 × D1/D3** da matriz da seção 2.4: o revendedor decide se **contorna a cota com várias contas**, e a plataforma decide se **exige identidade verificada**. Os payoffs foram reescritos como ordem de preferência de cada jogador (0 = pior, 2 = melhor), sem mudar a ordem que eles têm na matriz completa. Cada célula traz **(revendedor, defensor)**, e o negrito marca a melhor resposta, como na seção 2.4.

| Revendedor \ Defensor | **D1** Só limite por conta | **D3** Exige identidade verificada |
| :-- | :--: | :--: |
| **A1** Conta única | (1, **2**) | (**1**, 1) |
| **A2** Várias contas | (**2**, 0) | (0, **1**) |

1. **O que representa cada ação.** A1: comprar só os quatro ingressos de uma conta. A2: controlar várias contas e comprar quatro em cada uma. D1: aplicar só o limite por conta. D3: pedir identidade verificada antes da compra, para todos os compradores do evento.
2. **Por que cada payoff.** Para o revendedor, A2 contra D1 é o melhor resultado (2), porque acumula ingressos sem custo extra; A1 rende 1 nas duas colunas, porque são só quatro ingressos, com ou sem verificação; A2 contra D3 é o pior (0), porque ele paga pelas contas e a verificação barra as compras extras. Para o defensor, A1 contra D1 é o melhor (2): ninguém excede a cota e ninguém sofre atrito; D3 rende 1 nas duas linhas, porque contém as contas extras mas cobra tempo e dados de todos; A2 contra D1 é o pior (0), porque o revendedor tira ingressos dos legítimos sem reação.
3. **Melhores respostas.** Contra D1, o revendedor prefere A2 (2 > 1); contra D3, prefere A1 (1 > 0). Contra A1, o defensor prefere D1 (2 > 1); contra A2, prefere D3 (1 > 0).
4. **Estratégia dominante.** Nenhum dos dois tem: a melhor ação de cada um muda conforme a escolha do outro.
5. **Resultado em que ninguém melhora mudando sozinho.** Não existe em estratégias puras: em toda célula algum jogador ganha ao trocar de ação (com payoffs apenas ordinais, não calculamos equilíbrio em estratégias mistas). Partindo de (A1, D1), o revendedor passa para A2; o defensor responde com D3; o revendedor volta para A1; e, sem compras coordenadas, a verificação só cobraria atrito, então D1 volta a ser melhor. Esse giro depende da restrição às quatro combinações do recorte. Na matriz completa, A4 domina A1; por isso, o retorno a A1 não descreve as rodadas da seção 3, que seguem as alternativas adicionais até (A4, D4), conforme a seção 2.5.
6. **Se o resultado é bom para o sistema e para os legítimos.** O melhor resultado para o sistema e para os compradores legítimos é (A1, D1): cota respeitada e compra sem atrito. Ele não se sustenta, porque o revendedor ganha ao desviar para A2. A resposta que contém esse desvio (D3) recai sobre todos: os legítimos passam a verificar a identidade mesmo sem ter feito nada errado.

### 2.7 Limitações

Os valores são ordinais e ilustrativos. As conclusões qualitativas (cadeia de melhores respostas, equilíbrio em A4/D4, custo para o legítimo) dependem da ordem entre os payoffs, e não dos números exatos. No Trabalho 2, a simulação pode calibrá-los.
O jogo é de uma rodada: não captura aprendizado, reputação nem a descoberta gradual dos critérios de detecção, tratados na seção 3.
Não há estratégias mistas nem crença do defensor sobre a proporção de revendedores, e os erros de classificação (P2) entram apenas indiretamente, via atrito.
O comprador legítimo é modelado só pelo atrito e não escolhe estratégia.

<a id="modelo-dinamico"></a>

## 🔀 3. Modelo estratégico dinâmico

### 3.1 Rodadas adversariais

Uma **rodada** é uma etapa de simulação com um lote de tentativas de compra, seguido da observação dos resultados e do ajuste dos controles antes do lote seguinte. As quatro etapas consideram o mesmo evento, com estoque suficiente para observar as adaptações. As regras de cada etapa são informadas antes das novas tentativas e não alteram retroativamente compras já confirmadas.

As rodadas partem do limite inicial de quatro ingressos por conta. Em cada uma, o revendedor mantém o objetivo de concentrar ingressos, mas altera o meio usado após observar a resposta da plataforma. Entre rodadas, permanecem o **estoque restante**, os **ingressos já emitidos por conta ou titular**, o **histórico das tentativas** e os **controles adotados**. As compras confirmadas consomem parte do estoque e não são desfeitas automaticamente quando um controle é alterado; por isso, cada rodada também reduz as opções disponíveis para a seguinte. Os controles acumulados podem aumentar o atrito para compradores legítimos.

| Rodada | Ação do participante | Resposta do sistema ou defensor | O que se torna observável? | Adaptação para a rodada seguinte |
| :--- | :--- | :--- | :--- | :--- |
| **1 — Limite por conta** | O revendedor tenta comprar mais de quatro ingressos para o mesmo evento usando uma conta. | A plataforma aplica o limite de quatro ingressos por conta e recusa o excedente. | Para o revendedor, a recusa confirma a aplicação da cota por conta, inclusive com compras anteriores. Para o defensor, fica registrada uma tentativa acima do limite. | O revendedor cria ou controla várias contas e compra até quatro ingressos em cada uma. |
| **2 — Correlação por IP** | O revendedor usa contas diferentes para comprar mais ingressos do mesmo evento. | Ao identificar tentativas vindas do mesmo IP, a plataforma correlaciona as contas e retém temporariamente essas compras para revisão, sem tratar o IP como prova de identidade. | O revendedor percebe as retenções. O defensor observa contas distintas com tentativas próximas no mesmo IP, um indício de coordenação. Compradores legítimos na mesma rede também podem sofrer atrasos. | O revendedor distribui as tentativas por VPN ou por redes diferentes. |
| **3 — Verificação de identidade** | O revendedor continua as compras por contas e IPs diferentes. | Ao reconhecer que o IP não basta para limitar compras coordenadas, o administrador passa a exigir uma identidade verificada para comprar ingressos desse evento. | O revendedor percebe que mudar de IP não elimina a verificação. O defensor observa documentos repetidos entre contas e os resultados da verificação, mas não identifica toda coordenação. Legítimos gastam tempo e fornecem dados. | O revendedor recruta pessoas reais para comprar em seus próprios nomes e depois repassar os ingressos. |
| **4 — Ingressos nominais** | O revendedor coordena compras feitas por intermediários com identidades válidas. | A plataforma vincula o ingresso ao aplicativo do titular. Perto do evento, disponibiliza um QR code que muda periodicamente e é validado na entrada. O repasse do ingresso segue o fluxo oficial de transferência de titularidade. | O revendedor observa que compartilhar uma cópia estática do ingresso tem utilidade limitada. O defensor vê titulares e transferências oficiais. Compradores legítimos passam a depender do aplicativo e das regras de transferência. | O revendedor reavalia o custo da estratégia diante dos limites de transferência. Acordos externos e compras em nome do destinatário final mantêm o risco residual. |

### 3.2 Diagrama do ciclo adaptativo

O fluxograma em raias acompanha as quatro rodadas da tabela. As respostas da plataforma revelam informações ao revendedor; as tentativas observadas também orientam as mudanças do lado defensor. As notas indicam efeitos das defesas sobre compradores legítimos. A conferência na entrada aparece apenas como controle posterior, fora do fluxo principal de compra.

![Fluxograma em raias do ciclo adaptativo entre revendedor e plataforma](docs/diagramas/ciclo-adaptativo.png)

[Arquivo-fonte editável do diagrama em PlantUML](docs/diagramas/src/ciclo-adaptativo.puml).

### 3.3 Observação, adaptação e custos

- **Quem observa quem?** O revendedor observa limites, retenções, verificações e resultados das compras. A plataforma observa contas, horários, quantidades, redes utilizadas e resultados das verificações; esses sinais não identificam com certeza quem controla cada conta.
- **O que cada lado consegue mudar?** O revendedor pode mudar a quantidade e a coordenação das contas, as redes de acesso e o uso de intermediários. A plataforma pode ajustar limites, correlação de sinais, verificações e regras de transferência.
- **O que dispara uma adaptação?** Uma recusa ou retenção revela um limite ao revendedor; a plataforma adapta os controles quando observa padrões de tentativas que sugerem concentração ou quando uma defesa anterior se mostra insuficiente.
- **Quais são os custos?** Para o revendedor, são custos de manter contas, coordenar tentativas e recrutar intermediários, além do risco de perder compras. Para a plataforma, são custos operacionais e de tratamento de dados; para compradores legítimos, há tempo, verificações, recusas indevidas e restrições de transferência.
- **Onde pode surgir uma corrida armamentista?** Quando cada nova defesa leva o revendedor a adotar outro meio de coordenação e essa mudança leva a plataforma a impor controles mais abrangentes. O ciclo pode elevar custos e falsos positivos sem eliminar completamente a concentração de ingressos. Há assimetria: o revendedor paga pelas contas e intermediários que utiliza, enquanto controles obrigatórios como D3 e D4 geram custos para a plataforma e para todos os compradores do evento.

<a id="ameacas-e-riscos"></a>

## ⚠️ 4. Ameaças e riscos

### 4.1 Pontos de exploração

Cada ponto é uma interface, regra ou componente que o revendedor usa para concentrar ingressos, ligado aos pressupostos da seção 1.3 e às rodadas da seção 3.

| ID | Ponto de exploração | Fraqueza explorada | Rodadas |
| --- | --- | --- | --- |
| **E1** | Cadastro de contas | Criar uma conta nova quase não custa (P1). | 1 e 2 |
| **E2** | Limite de quatro ingressos por conta, na compra | A cota é contada por conta, não por pessoa (P1). | 1 e 2 |
| **E3** | Correlação por IP, no registro de tentativas | O IP muda com VPN e é compartilhado por compradores legítimos (P2). | 2 e 3 |
| **E4** | Respostas da compra (aceite, retenção, recusa, verificação) | Respostas detalhadas dão pistas dos critérios internos (P4). | Todas |
| **E5** | Verificação de identidade (serviço externo) | Uma identidade válida não prova que o comprador age por conta própria (P3). | 3 e 4 |
| **E6** | Emissão de ingresso nominal e transferência | Transferências permitidas e compras em nome do destinatário final não impedem a revenda (P5). | 4 |

### 4.2 Diagrama de superfície de ataque

O diagrama segue o fluxo de compra, do cadastro à emissão do ingresso. Componentes com borda vermelha são os pontos E1 a E6, com a fraqueza escrita no próprio componente. Setas laranja são ações do revendedor, e a seta laranja tracejada é o canal de observação usado em todas as rodadas. O painel do administrador aplica os controles ajustados na seção 3: limite, sinais de correlação e ingressos nominais.

![Diagrama de superfície de ataque do ScalperObliterator3000](docs/diagramas/superficie-de-ataque.png)

[Arquivo-fonte editável do diagrama em SVG](docs/diagramas/src/superficie-de-ataque.svg).

### 4.3 Cenários de ameaça

O prefixo **AM** evita confusão com as estratégias A1 a A4 do revendedor na seção 2.

- **AM1:** Um **revendedor** pode **comprar quatro ingressos em cada uma de várias contas** por meio do **cadastro e da regra de limite por conta (E1, E2)**, aproveitando **o pressuposto de uma conta por interessado (P1)**, causando **concentração de ingressos acima da cota** sobre **a distribuição justa do estoque**.
- **AM2:** Um **revendedor** pode **distribuir as compras por VPN ou redes diferentes** por meio da **correlação por IP (E3)**, aproveitando **o pressuposto de que o IP revela compras coordenadas (P2)**, causando **compras coordenadas não detectadas e concentração de ingressos** sobre **a distribuição justa do estoque**. A retenção de legítimos em redes compartilhadas é um possível efeito colateral da defesa baseada em IP.
- **AM3:** Um **revendedor** pode **recrutar intermediários reais que compram em seus nomes e repassam os ingressos** por meio da **verificação de identidade (E5)**, aproveitando **o pressuposto de que identidade verificada impede a concentração (P3)**, causando **concentração com identidades válidas** sobre **a distribuição justa do estoque**.
- **AM4:** Um **revendedor** pode **fazer compras de sondagem e comparar as respostas** por meio das **respostas da compra (E4)**, aproveitando **a falha do pressuposto de que as respostas não expõem critérios internos (P4)**, causando **adaptação mais rápida e barata às defesas** sobre **a eficácia dos controles**.
- **AM5:** Um **revendedor** pode **repassar ingressos nominais por transferências permitidas ou comprar em nome do destinatário final** por meio da **titularidade e transferência do ingresso (E6)**, aproveitando **a falha do pressuposto de que o controle nominal impede a revenda (P5)**, causando **a revenda de ingressos que passaram pelos controles** sobre **a distribuição justa e a confiança no ingresso nominal**.

### 4.4 Avaliação de riscos

Probabilidade e impacto em escala de 1 a 3; risco = probabilidade × impacto. As notas são estimativas qualitativas para o cenário hipotético, sem medições empíricas.

| ID | Cenário de ameaça | Ponto de exploração | Pressuposto ou fraqueza | Ativo afetado | Probabilidade | Impacto | Risco |
| --- | --- | --- | --- | --- | ---: | ---: | ---: |
| **AM1** | Várias contas com quatro ingressos cada | E1, E2 | P1: uma conta por interessado | Distribuição justa do estoque | 3 | 3 | **9** |
| **AM2** | Contas distribuídas por VPN ou redes diferentes | E3 | P2: IP indica compras coordenadas | Distribuição justa do estoque | 2 | 3 | **6** |
| **AM3** | Intermediários reais com identidade válida | E5 | P3: identidade impede concentração | Distribuição justa do estoque | 2 | 3 | **6** |
| **AM4** | Sondagem dos critérios pelas respostas | E4 | P4: respostas não expõem critérios internos | Eficácia dos controles | 3 | 2 | **6** |
| **AM5** | Repasse de ingressos nominais | E6 | P5: controle nominal impede revenda | Distribuição justa; confiança no ingresso | 2 | 2 | **4** |

- **AM1:** é a melhor resposta contra a regra inicial (A2 contra D1, seção 2.4) e custa pouco; cada conta extra tira quatro ingressos dos legítimos.
- **AM2:** só surge depois da correlação por IP e exige gerenciar redes para muitas contas; a concentração é a mesma de AM1.
- **AM3:** recrutar e coordenar pessoas custa caro, mas cada intermediário é indistinguível de um comprador legítimo.
- **AM4:** toda tentativa já gera uma resposta, sem custo extra; não concentra ingressos sozinha, mas acelera AM1 a AM3.
- **AM5:** aparece na rodada 4. Mesmo com o QR code dinâmico e a conferência na entrada, uma transferência permitida pode cumprir um acordo negociado fora da plataforma. A compra também pode ser feita diretamente em nome do destinatário final.

### 4.5 Resposta à ameaça prioritária (AM1)

**AM1** tem o maior risco (9). AM2 e AM3 são adaptações para manter a concentração depois que a plataforma reage; AM4 facilita o aprendizado dos controles.

1. **Resposta do sistema.** A cota de quatro ingressos passa a ser contada **por titular verificado**, somando as contas do mesmo documento. A verificação é pedida só no checkout deste evento, com reserva temporária do carrinho e expiração após prazo predefinido, para limitar a retenção de estoque sem concluir a compra. O IP é usado apenas para priorizar revisões, sem determinar recusas por si só, e as respostas ficam **uniformes** ("compra em análise" ou "limite do titular atingido"). O painel acompanha os ingressos por titular, a taxa de compras retidas e a proporção de contestações aceitas, que indica falsos positivos entre os casos contestados.

   Se a concentração persistir via intermediários (AM3), a plataforma pode aplicar D4 como controle posterior à compra. O ingresso fica vinculado ao aplicativo do titular, com QR code rotativo disponibilizado perto do evento. A plataforma pode limitar e registrar as transferências oficiais e oferecê-las pelo valor de face para reduzir o incentivo à revenda por esse canal. A validação na entrada passa a usar o ingresso do titular atual. Nesse cenário, o benefício esperado sobre o repasse deve ser avaliado junto com o atrito para compradores legítimos, especialmente em caso de falha de acesso ao aplicativo ou necessidade legítima de transferência.
2. **Informação revelada.** O revendedor aprende que a cota passou a ser por pessoa, que o documento é o identificador decisivo e em que momento a verificação ocorre. Com respostas uniformes, não sabe mais qual sinal causou uma retenção, mas ainda vê sua taxa de aprovação.
3. **Adaptação do adversário.** Pela cadeia de melhores respostas da seção 2.5, o revendedor passa para **AM3**: intermediários reais ou documentos de familiares, cada um com até quatro ingressos. Também pode verificar se contas antigas escapam da verificação.
4. **Efeitos colaterais.** Compradores legítimos fornecem dados pessoais e gastam mais tempo no checkout; quem não tem documento aceito ou enfrenta falha no serviço externo pode perder a compra; grupos com mais de quatro pessoas precisam de outro titular. A plataforma passa a guardar dados sensíveis, com coleta mínima e prazo de retenção definido.
5. **Risco residual.** A cota por titular contém a concentração por contas ligadas ao mesmo documento, mas cada intermediário ainda pode comprar dentro da própria cota. D4 dificulta o repasse depois da emissão. O controle cobre a titularidade e as transferências registradas, e a plataforma continua sem observar acordos externos. As notas abaixo são estimativas qualitativas da cota por titular e das demais medidas iniciais da seção 4.5. O efeito adicional do QR code rotativo sobre AM3 e AM5 permanece uma hipótese a avaliar.

   | ID | Antes (P × I) | Após a cota por titular e os controles no checkout (P × I) | Motivo |
   | --- | ---: | ---: | --- |
   | **AM1** | 3 × 3 = 9 | 1 × 3 = **3** | Contas do mesmo titular somam na mesma cota. |
   | **AM2** | 2 × 3 = 6 | 1 × 3 = **3** | Mudar de IP não supera a cota por titular; o uso de pessoas distintas é tratado em AM3. |
   | **AM3** | 2 × 3 = 6 | 3 × 3 = **9** | Intermediários viram o caminho mais barato. |
   | **AM4** | 3 × 2 = 6 | 3 × 1 = **3** | Respostas uniformes dão menos pistas. |
   | **AM5** | 2 × 2 = 4 | 2 × 2 = **4** | A cota por titular atua no checkout. Acordos externos e compras em nome do destinatário continuam possíveis. |

   A próxima reação do defensor seria buscar padrões entre titulares distintos, como o mesmo meio de pagamento ou transferências para o mesmo destino. Esses sinais também seriam indícios, não provas, e reabririam o ciclo da seção 3.
6. **O que preservar.** A distribuição justa do estoque, sem buscá-la a qualquer custo: regra pública e previsível (quatro por titular), atrito proporcional ao risco do evento, canal de contestação para compras retidas por engano, coleta mínima de dados e disponibilidade da venda no pico de demanda.

<a id="conclusao"></a>

## 🏁 5. Conclusão

- **O que torna o sistema adversarial?** O revendedor quer concentrar ingressos acima da cota, e a plataforma quer distribuí-los entre compradores legítimos. O limite por conta é a regra que um lado explora e o outro defende (seções 1.3 e 1.5).
- **Como os participantes decidem?** Cada lado escolhe a melhor resposta à ação do outro. No recorte 2 × 2 não há equilíbrio em estratégias puras (seção 2.6); com todas as estratégias, a cadeia de melhores respostas termina em (A4, D4) (seção 2.5).
- **Como a interação evolui?** Cada recusa, retenção ou verificação revela um critério ao revendedor, que muda o meio sem mudar o objetivo: conta única, várias contas, redes distintas, intermediários (seção 3). Cada defesa nova acrescenta atrito para os legítimos.
- **Depois que o sistema responder, o que o outro lado aprenderá e tentará fazer em seguida?** Com a cota por titular verificado (seção 4.5), o revendedor aprende que o documento é o identificador decisivo e passa a recrutar intermediários reais (AM3). A plataforma, então, procuraria padrões entre titulares distintos, e o ciclo recomeça.

<a id="referencias"></a>

## 📚 6. Referências

As fontes usadas (aulas da disciplina, teoria dos jogos e documentação das ferramentas de diagrama) estão em [`docs/fontes/referencias.md`](docs/fontes/referencias.md), com a seção do relatório em que cada uma foi usada.

<a id="uso-de-ia"></a>

## 🤖 7. Uso de IA generativa

- **Ferramentas:** Claude Code e Claude (Anthropic); ChatGPT/Codex (OpenAI).
- **Tarefas:** apoio à redação e revisão das seções 1 a 5, organização das referências e correção de links; avaliação externa do relatório com Claude; revisão pontual com ChatGPT/Codex dos pressupostos (1.3), da interpretação do modelo estático (2), das rodadas (3) e da coerência das ameaças e do risco residual (4).
- **Verificação:** cada item foi conferido com o checklist do enunciado; os payoffs da seção 2.6 foram conferidos contra a matriz da seção 2.4; os links das referências foram abertos um a um; e o texto gerado foi lido e ajustado antes de entrar no relatório.
