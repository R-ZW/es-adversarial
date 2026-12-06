<a id="inicio"></a>

# ```🎟️ ScalperObliterator3000 🎟️```

**[📖 README](#inicio)** · [📘 Trabalho 1 — Relatório completo](docs/trabalho-1.md) · [📗 Trabalho 2 — Relatório completo](docs/trabalho-2.md)

> **Os relatórios completos do T1 e do T2 estão em [docs/](docs/) e podem ser acessados pelos links acima.** O **T1** apresenta a proposta, os modelos estratégicos e a análise de riscos. O **T2** documenta a implementação, os procedimentos de reprodução, a avaliação e os resultados. Este README é o guia para instalar, executar e navegar pelo repositório.

[![Testes](https://github.com/R-ZW/es-adversarial/actions/workflows/testes.yml/badge.svg)](https://github.com/R-ZW/es-adversarial/actions/workflows/testes.yml)

<a id="documentacao"></a>



## 📚 Documentação e equipe

#### **Vídeo de apresentação do Trabalho 1:** [https://youtu.be/FkPnhqetj9w](https://youtu.be/FkPnhqetj9w)
#### **Vídeo de apresentação do Trabalho 2**: [https://youtu.be/HXXryZqq8BU](https://youtu.be/HXXryZqq8BU)
#### **Slides da apresentação do Trabalho 1:** [Abrir PDF](docs/slides/T1%20-%20An%C3%A1lise%20de%20um%20Sistema%20Aversarial.pdf)
#### **Slides da apresentação do Trabalho 2:** [Abrir PDF](docs/slides/T2%20-%20Implementação%20de%20um%20Sistema%20Adversarial%20com%20Agentes.pdf)


| Link | Conteúdo |
| --- | --- |
| [📘 Trabalho 1](docs/trabalho-1.md) | Relatório completo da proposta, estratégias, diagramas e análise de riscos. |
| [📗 Trabalho 2](docs/trabalho-2.md) | Relatório completo da implementação, fichas dos agentes, procedimentos, resultados e limitações. |
| [🎬 Demonstração](docs/demonstracao.md) | Roteiro da bilheteria, da simulação e da portaria. |
| [📊 Evidências](docs/evidence/README.md) | Exportações, métricas, fórmulas e instruções para reproduzir o relatório. |
| [📎 Referências](docs/fontes/referencias.md) | Fontes da disciplina, do modelo estratégico e dos diagramas. |

### 👥 Integrantes

| GitHub | Integrante | Matrícula |
| --- | --- | --- |
| `INARI18` | Beatriz Roland Machado | 2310101585 |
| `CristhianKapelinski` | Cristhian Eduardo Kapelinski de Avila | 2310100609 |
| `guimsk` | Guilherme Muller Schweitzer Klauberg | 2310101588 |
| `chicosbg` | Luis Francisco Brum Gomes | 2310100558 |
| `R-ZW` | Reinaldo Zimmer Wendt | 2310100642 |

## 🧭 Sumário

1. [🎯 Visão geral](#visao-geral)
2. [📦 Pré-requisitos](#pre-requisitos)
3. [⚙️ Instalação e configuração inicial](#instalacao)
4. [▶️ Como executar](#como-executar)
5. [♟️ Proposta adversarial — Trabalho 1](#proposta-t1)
6. [🗂️ Estrutura de diretórios](#estrutura)
7. [🏗️ Arquitetura da implementação](#arquitetura)
8. [📊 Resultados e evidências — Trabalho 2](#resultados)
9. [🧪 Testes automatizados](#testes-automatizados)

<a id="visao-geral"></a>

## 🎯 1. Visão geral

Protótipo da disciplina de **Engenharia de Software Adversarial** da UNIPAMPA. Em uma venda de ingressos de alta demanda, o **Revendedor** busca concentrar ingressos para revenda, enquanto o **Defensor** busca preservar o acesso dos compradores legítimos e pondera o atrito que cada controle adiciona ao checkout.

| Componente | O que você pode fazer |
| --- | --- |
| **Bilheteria web** | Navegar pelo catálogo, abrir vendas, comprar, revisar pedidos, verificar titulares, transferir ingressos e validar a entrada com QR. Compras e transferências usam pagamento simulado. |
| **Simulação com agentes** | Observar uma venda fictícia isolada por rodadas. O Revendedor propõe comprar ou aguardar. O Defensor observa os desfechos e define a política da próxima rodada. |
| **Evidências** | Ler históricos por ID, exportar JSON e gerar um relatório Markdown com ações, políticas, desfechos e denominadores. |

<a id="pre-requisitos"></a>

## 📦 2. Pré-requisitos

| Requisito | Uso |
| --- | --- |
| **Git** | Clonar o repositório. |
| **Python 3.12** e **uv** | Criar o ambiente e instalar as versões do lockfile. A versão de Python do projeto está em [`.python-version`](.python-version). |
| **Navegador** | Acessar a bilheteria e o painel de simulação local. |
| **`GROQ_API_KEY`** | Necessária para avançar rodadas que solicitam uma decisão do modelo. A bilheteria, a consulta do histórico, a exportação, o relatório e os testes funcionam sem ela. |

<a id="instalacao"></a>

## ⚙️ 3. Instalação e configuração inicial

Clone o projeto e instale as dependências pelo lockfile. Os exemplos abaixo usam PowerShell e partem da raiz do repositório.

```powershell
git clone https://github.com/R-ZW/es-adversarial.git
cd es-adversarial
uv sync --locked
```

Para executar os agentes, crie `.env` a partir do [modelo](.env.example) caso o arquivo ainda não exista. Abra `.env` e substitua o valor de exemplo de `GROQ_API_KEY` pela sua chave.

```powershell
if (-not (Test-Path -LiteralPath .env)) {
    Copy-Item -LiteralPath .env.example -Destination .env
}
```

<a id="como-executar"></a>

## ▶️ 4. Como executar

<a id="bilheteria-web"></a>

### 🛒 4.1 Bilheteria web

```powershell
uv run python src/web.py --mode demo
```

Abra o [catálogo em 127.0.0.1:8000](http://127.0.0.1:8000), clique em **Carregar exemplos** e use **Selecionar perfil** para entrar como comprador fictício ou como **Administração**. Para conferir uma compra, abra a venda D2 como comprador, revise o pedido e confirme o pagamento simulado. O desfecho aparece em **Meus pedidos** e os ingressos confirmados ficam em **Meus ingressos**. [Roteiro completo da bilheteria](docs/trabalho-2.md#roteiro-de-demonstração-na-web)

O modo com cadastro, login e conferência documental presencial é iniciado separadamente. Para habilitar a administração em uma base real nova, cadastre o primeiro administrador pelo terminal e siga o guia de acesso. [Acesso e perfis no T2](docs/trabalho-2.md#acesso-à-bilheteria-web) · [Portaria e câmera](docs/trabalho-2.md#qr-de-entrada-e-portaria-web)

```powershell
uv run python src/web.py --init-admin admin-local
uv run python src/web.py --mode real --port 8001
```

<a id="agentes"></a>

### 🤖 4.2 Simulação com agentes

Com os exemplos carregados no modo demonstração e a chave configurada, abra **Administração → Simulação**. Escolha o evento, o cenário e a política inicial. Crie a venda e avance uma rodada por vez. O painel também abre execuções locais pelo ID para conferir a cadeia **ação → resposta → observação → próxima decisão**. [Guia do painel](docs/trabalho-2.md#acompanhar-a-simulação-na-web)

Pela CLI, obtenha o ID de **Festival de Rua · Demo D2** com `list-events`. O comando `start` imprime o ID da nova execução e avança uma rodada neste exemplo.

```powershell
uv run python src/main.py list-events
$evento = 'COLE_O_ID_DO_EVENTO_D2'
uv run python src/main.py start --event $evento --scenario shared_network --seed 42 --policy D2 --stock 16 --rounds 4 --steps 1

$execucao = 'COLE_O_ID_DA_EXECUCAO'
uv run python src/main.py history $execucao
uv run python src/main.py resume $execucao --steps 1
uv run python src/main.py export $execucao --output tmp/evidencia.json
```

| Comando | Usa |
| --- | --- |
| `list-events` | O catálogo de demonstração carregado pela web. |
| `start` e `resume` | Uma venda fictícia isolada, com avanço de rodadas e decisões dos papéis ativos. |
| `history` e `export` | Uma execução **salva localmente**, identificada pelo ID. |
| `report` | Um ou mais JSONs já exportados. Funciona em uma cópia recém-clonada. |

Para consultar evidências sem abrir o painel nem chamar o modelo, leia o [relatório já publicado](docs/evidence/relatorio.md) ou gere uma versão local. [Entradas e reprodução do relatório](docs/evidence/README.md#gerar-o-relatório-localmente)

```powershell
uv run python src/main.py report docs/evidence/rede-compartilhada.json --output tmp/relatorio-rede.md
```

<a id="proposta-t1"></a>

## ♟️ 5. Proposta adversarial — Trabalho 1

O T1 modela um conflito em torno de um estoque limitado. A matriz apresenta estratégias de compra **A1–A4** e defesas **D1–D4** com utilidades ordinais. O modelo dinâmico organiza as reações em rodadas. A análise de riscos examina o impacto dos controles sobre o estoque e sobre quem segue as regras. [Relatório completo do T1](docs/trabalho-1.md) · [Matriz de estratégias](docs/trabalho-1.md#modelo-estatico)

### 🧩 5.1 Contexto do sistema

O diagrama situa comprador legítimo, revendedor, administração e serviços externos em relação à plataforma.

![Diagrama de contexto do T1 com os atores da bilheteria e os serviços externos](docs/diagramas/contexto.png)

[Contexto no T1](docs/trabalho-1.md#14-diagrama-de-contexto) · [Fonte editável em Structurizr DSL](docs/diagramas/src/contexto.dsl)

### 🔄 5.2 Ciclo adaptativo

O fluxograma do T1 mostra como as respostas da plataforma se tornam observações para a próxima rodada.

![Fluxograma em raias com as decisões sucessivas do revendedor e da plataforma](docs/diagramas/ciclo-adaptativo.png)

[Modelo dinâmico no T1](docs/trabalho-1.md#modelo-dinamico) · [Fonte editável em PlantUML](docs/diagramas/src/ciclo-adaptativo.puml)

### 🛡️ 5.3 Superfície de ataque

O mapa localiza os pontos em que o cadastro, o checkout, a emissão e a apresentação do ingresso entram na análise de risco.

![Mapa da superfície de ataque da plataforma de ingressos](docs/diagramas/superficie-de-ataque.png)

[Ameaças e riscos no T1](docs/trabalho-1.md#ameacas-e-riscos) · [Fonte editável em SVG](docs/diagramas/src/superficie-de-ataque.svg)

<a id="estrutura"></a>

## 🗂️ 6. Estrutura de diretórios

### 📁 6.1 Raiz do projeto

```text
📁 es-adversarial/
├── 📖 README.md                    Guia de uso e navegação
├── ⚙️ pyproject.toml               Dependências e metadados do projeto
├── 🔒 uv.lock                      Versões resolvidas pelo uv
├── 🐍 .python-version              Versão padrão do ambiente
├── 🔑 .env.example                 Modelo da configuração Groq
├── 🚫 .gitignore                   Credenciais, bancos locais e artefatos gerados
├── 👥 .mailmap                     Aliases confirmados no histórico Git
├── 🔧 .github/
│   └── 🧪 workflows/testes.yml     Suíte, cobertura e inicialização da web
├── 📦 src/
│   ├── 🌐 web.py                   Ponto de entrada da bilheteria
│   ├── ⌨️ main.py                  Ponto de entrada da CLI dos agentes
│   ├── 🎟️ scalper_obliterator_3000/ Plataforma de ingressos
│   └── 🤖 agents/                  Orquestração e análise do experimento
├── 📚 docs/
│   ├── 📘 trabalho-1.md            Relatório completo da proposta
│   ├── 📗 trabalho-2.md            Relatório completo da implementação
│   ├── 🎬 demonstracao.md          Roteiro de apresentação
│   ├── 🗺️ diagramas/               Diagramas do T1 e fontes em src/
│   ├── 📽️ slides/                  Slides das apresentações
│   ├── 📎 fontes/                  Referências da disciplina e da proposta
│   └── 📊 evidence/                Exportações JSON e sua análise
│       ├── ⚖️ comparacao-politicas/ Diagnóstico inicial D1 × D3
│       ├── 🌱 cinco-sementes/      Protocolo, manifesto, registros e resultados
│       └── 📊 relatorio.md         Consolidação dos históricos por rodada
└── 🧪 tests/                       Suíte unittest da bilheteria e da simulação
```

### 🧱 6.2 Pacote da bilheteria

```text
🎟️ src/scalper_obliterator_3000/
├── 🧱 domain/
│   ├── 📐 models.py                  Eventos, vendas, pedidos e ingressos
│   ├── 🛡️ policies.py                Cota, estoque e verificações do checkout
│   ├── 🔐 access.py                  Tipos de acesso e sessão
│   ├── 🌐 networks.py                Normalização dos sinais de rede
│   ├── 🪪 holder_documents.py        Validação do identificador documental
│   └── 🚪 admissions.py              Regras e dados da validação de entrada
├── 🧩 application/
│   ├── 🔌 ports.py                   Contratos dos repositórios
│   ├── 👥 accounts.py                Casos de uso de contas
│   ├── 🔐 access.py                  Autenticação e sessões
│   ├── 🛍️ sales.py                   Catálogo, abertura de vendas e controles
│   ├── 🛒 checkout.py                Pedidos, titularidade e revisão
│   ├── 🎫 tickets.py                 Carteira e transferência de ingressos
│   └── 🚪 admissions.py              Apresentação do ingresso e registro de entrada
├── 💾 infrastructure/
│   ├── 💾 sqlite_repository.py       Repositório transacional da bilheteria
│   ├── 🔐 web_access.py              Credenciais, sessões, rascunhos e relógio demo
│   ├── 🗃️ schema.sql                 Esquema inicial do SQLite
│   ├── 🔄 migrations.py              Aplicação e controle das migrações
│   ├── 🔄 002_*.sql a 010_*.sql      Migrações versionadas
│   ├── 🎭 demo_data.py               Eventos e contas fictícias
│   ├── ⏱️ reservations.py            Estoque reservado e expirações
│   ├── 🪪 holder_verification.py     Registro da conferência documental
│   ├── 🔁 ticket_transfers.py        Titularidade e histórico de repasses
│   └── 🚪 admissions.py              Persistência do uso e dos dados de entrada
└── 🖥️ presentation/
    ├── 🔤 formatting.py              Formatação de valores e desfechos
    ├── 🎫 qr_images.py               Renderização do QR
    └── 🌐 web/
        ├── 🧭 app.py                 Rotas Starlette, middleware e dependências
        ├── 🔐 access.py              Login, perfis de demonstração e permissões
        ├── 📅 events.py              Catálogo administrativo e controles da venda
        ├── 🛒 orders.py              Checkout, histórico e carteira
        ├── 🔎 reviews.py             Fila de revisão e contestação
        ├── 🪪 verifications.py       Fluxos de verificação de titular
        ├── 🔁 transfers.py           Repasse nominal e histórico
        ├── 🚪 admissions.py          QR e tela de portaria
        ├── 📝 forms.py               Leitura e validação de formulários
        ├── 🎛️ simulation.py          Adaptador do painel de simulação
        ├── 📊 simulation_evidence.py Projeção das evidências para o painel
        ├── 🖼️ templates/             Layout, catálogo e telas de cada operação
        │   └── 🎛️ simulation/         Configuração, rodadas e cadeia de decisões
        └── 🎨 static/
            ├── 🎨 bilheteria.css     Estilos da aplicação
            ├── 📷 admission-camera.js Leitura do QR pela câmera do navegador
            ├── 🎫 ticket-qr.js       Atualização do QR na carteira
            ├── 🎛️ simulation.js      Comportamento do painel de simulação
            └── 📦 vendor/           Bootstrap e jsQR servidos localmente
```

### 🧠 6.3 Pacote dos agentes

```text
🤖 src/agents/
├── 📅 catalog.py                    Carrega os eventos do catálogo de demonstração
├── 🎭 scenarios.py                  Entradas sintéticas, sementes, políticas e modos
├── 🗂️ sessions.py                   Cria e reabre uma venda isolada
├── 🧪 experiment.py                 Guarda a configuração e o progresso das rodadas
├── 🔄 rounds.py                     Orquestra e retoma cada rodada
├── 👀 observations.py               Seleciona o que cada papel pode observar
├── 🕘 round_history.py              Resume rodadas anteriores e calcula as mudanças
├── 🛒 buyer.py                      Agente Revendedor e ferramentas de compra
├── 🛡️ defender.py                   Agente Defensor e ferramentas de política
├── ✅ buyer_decisions.py            Ações, limites e validação das propostas de compra
├── ✅ defender_decisions.py         Indicadores e validação das propostas de política
├── 🎛️ controls.py                   Defesa fixa e compra fixa no máximo permitido
├── ⚙️ runtime.py                    Configuração Groq e gravação dos registros
├── 📊 evaluation.py                 Exportação pública, métricas e cadeia de decisões
└── 📄 reporting.py                  Consolidação Markdown de exportações JSON
```

<a id="arquitetura"></a>

## 🏗️ 7. Arquitetura da implementação

### 🧩 7.1 Visão de conjunto

A aplicação é organizada como um **monólito modular em Python**. A bilheteria web e a CLI são pontos de entrada. O painel e a CLI chamam o mesmo orquestrador da simulação. A diferença está no banco que cada fluxo usa. A bilheteria opera a base do modo escolhido. Cada simulação abre uma venda independente com um banco próprio e reaproveita o serviço de checkout.

```mermaid
flowchart TB
    person["Navegador"] --> web["Bilheteria web<br/>src/web.py"]
    operator["Terminal"] --> cli["CLI da simulação<br/>src/main.py"]
    web --> manual["Compras · administração · portaria"]
    web --> panel["Painel administrativo de simulação"]
    panel --> experiment["Orquestrador de rodadas"]
    cli --> experiment
    experiment <--> model["Agentes Agno<br/>modelo via Groq"]
    manual --> checkout["Serviço de checkout"]
    experiment --> checkout
    manual --> webdb[("SQLite da bilheteria<br/>modo real ou demonstração")]
    experiment --> rundb[("SQLite e JSON<br/>por execução isolada")]
    checkout -. "pedido na base do fluxo" .-> webdb
    checkout -. "pedido na base do fluxo" .-> rundb
```

### 🛒 7.2 Bilheteria web e regras de checkout

```mermaid
flowchart LR
    web["Apresentação<br/>Rotas Starlette<br/>Templates Jinja2"]
    services["Aplicação<br/>Acesso · Catálogo<br/>Checkout · Carteira · Entrada"]
    domain["Domínio<br/>Modelos e regras"]
    ports["Contratos<br/>application/ports.py"]
    adapter["Infraestrutura<br/>Repositórios SQLite"]
    db[("Base do modo ativo")]
    web --> services
    services --> domain
    services --> ports
    adapter -. implementa .-> ports
    adapter --> domain
    adapter --> db
```

| Camada | Responsabilidade na execução | Onde começar |
| --- | --- | --- |
| **Apresentação** | Converte formulários em solicitações, confere o acesso às páginas e mostra os desfechos. `create_app` configura rotas, middleware, templates e injeta as dependências dos serviços. | [Composição da web](src/scalper_obliterator_3000/presentation/web/app.py) · [Páginas de pedidos](src/scalper_obliterator_3000/presentation/web/orders.py) |
| **Aplicação** | Expõe os casos de uso. O checkout recebe uma solicitação, consulta o estado do pedido e encaminha verificação, contestação e decisão. Carteira, repasse e entrada têm serviços próprios. | [Serviço de checkout](src/scalper_obliterator_3000/application/checkout.py) · [Contratos](src/scalper_obliterator_3000/application/ports.py) |
| **Domínio** | Define estados, controles e invariantes de estoque, cota, titularidade e entrada usados pelos serviços e pela persistência. | [Modelos](src/scalper_obliterator_3000/domain/models.py) · [Políticas](src/scalper_obliterator_3000/domain/policies.py) |
| **Infraestrutura** | Executa transações, conserva pedidos e ingressos, aplica migrações e mantém o estado de acesso e o relógio de demonstração. | [Repositório da bilheteria](src/scalper_obliterator_3000/infrastructure/sqlite_repository.py) · [Repositório web](src/scalper_obliterator_3000/infrastructure/web_access.py) |

O checkout confere venda, estoque e cota antes de admitir a compra. Quando a verificação de titular está ativa, o pedido recebe uma reserva temporária. A conclusão da verificação reavalia a cota e a revisão por rede quando configurada. Um pedido encaminhado à revisão fica sem reserva. A aprovação revalida cota e saldo. A confirmação emite ingressos para a carteira. [Compras, revisão e titularidade no T2](docs/trabalho-2.md#eventos-e-compras-na-interface-web)

```mermaid
stateDiagram-v2
    direction TB
    state "Pedido recebido" as Received
    state "Aguardando verificação" as Verification
    state "Em revisão" as Review
    state "Confirmado" as Confirmed
    state "Recusado" as Refused

    [*] --> Received
    Received --> Verification: reserva temporária
    Received --> Review: sinal de rede
    Received --> Confirmed: controles atendidos
    Received --> Refused: estoque ou cota insuficiente
    Verification --> Review: titular validado, revisão exigida
    Verification --> Confirmed: titular e cota validados
    Verification --> Refused: falha, expiração ou cota
    Review --> Confirmed: aprovação e revalidação
    Review --> Refused: recusa ou falha na revalidação
```

### 🤖 7.3 Agentes e ciclo de uma rodada

O evento de demonstração fornece a configuração de referência. O cenário define a demanda, o orçamento e as chegadas sintéticas. O relógio lógico avança 30 segundos entre rodadas. O orquestrador registra a proposta do Revendedor, processa as chegadas de fundo e aplica a proposta ao checkout. Com os desfechos gravados, solicita a política do Defensor. Essa política passa a valer para as compras da rodada seguinte.

```mermaid
sequenceDiagram
    actor O as Operador
    participant R as Orquestrador
    participant B as Revendedor
    participant C as Checkout isolado
    participant D as Defensor
    O->>R: Avançar ou retomar
    R->>B: Política, estoque, recursos e pedidos próprios
    B-->>R: Comprar ou aguardar, com sinal validado
    R->>C: Processar chegadas e compra proposta
    C-->>R: Pedidos, desfechos e estoque restante
    R->>D: Indicadores da rodada e do acumulado
    D-->>R: Manter ou trocar a política, com sinal validado
    R->>C: Aplicar política para a próxima rodada
    R-->>O: Publicar o resultado e a fase persistida
```

| Papel | Observação e memória | Decisão |
| --- | --- | --- |
| **Revendedor** | Regras públicas, estoque, cota, orçamento, demanda, limite da proposta e pedidos próprios. A observação mostra o que mudou desde a rodada anterior. | `buy` com quantidade inteira dentro da margem ou `wait` com quantidade zero. O sinal pode citar um pedido próprio verificável. |
| **Defensor** | Estoque, pedidos e indicadores de concentração, simultaneidade, revisões, contestações e verificações quando disponíveis. O recorte pode ser por rodada ou acumulado. | Mantém ou escolhe **D1**, **D2** ou **D3** e cita um indicador disponível. |

Os agentes usam **Agno** com o modelo `openai/gpt-oss-120b` via Groq. Cada papel tem seu próprio histórico SQLite. Além da última interação com o modelo, as ferramentas fornecem um resumo de até duas rodadas concluídas, específico para o papel. O agente propõe, as ferramentas validam e o orquestrador aplica os efeitos.

#### 🛡️ 7.3.1 Políticas de checkout

| Política | Controles aplicados |
| --- | --- |
| **D1** | Cota por conta. |
| **D2** | Cota por conta e revisão por rede. |
| **D3** | Revisão por rede, verificação e cota por titular. |

#### 🎛️ 7.3.2 Modos de decisão

| Opção da CLI | Quem produz as propostas |
| --- | --- |
| `--control none` | Os dois agentes usam o modelo. |
| `--control defender` | O Defensor mantém a política inicial. O Revendedor usa o modelo. |
| `--control buyer` | O Revendedor compra no máximo permitido ou aguarda com margem zero. O Defensor usa o modelo. |

As políticas e os modos são parâmetros independentes. O **D4** do T1 corresponde aos recursos de titularidade, repasse e portaria da bilheteria. O experimento compara as políticas de checkout **D1–D3**. [Comparação entre modos](docs/trabalho-2.md#comparar-os-modos-de-decisão) · [Relação entre T1 e T2](docs/trabalho-2.md#relação-com-o-trabalho-1)

### 💾 7.4 Persistência, retomada e evidências

O progresso da rodada é salvo ao passar por **Revendedor → Checkout → Defensor → Aplicação da política → Concluída**. Se houver uma interrupção, o mesmo ID recupera a fase e as propostas já registradas. A bilheteria e o experimento usam os caminhos abaixo por padrão.

```text
📂 tmp/                               Dados locais ignorados pelo Git
├── 💾 ticketing-demo.sqlite3         Catálogo e operação da bilheteria em demonstração
├── 💾 ticketing.sqlite3              Base da bilheteria no modo real
└── 🧪 experiments/
    └── 📁 <id-da-execucao>/
        ├── 💾 ticketing.sqlite3      Estoque, pedidos e políticas da venda isolada
        ├── ⚙️ session.json           Parâmetros, participantes e rótulos de avaliação
        ├── ⚙️ experiment.json        Limite de rodadas e início do relógio lógico
        ├── 🔒 execution-lock.sqlite3 Bloqueio de avanços concorrentes do mesmo ID
        ├── 🔄 rounds/                Propostas, fases, compras e desfechos por rodada
        ├── 🛒 buyer-decisions/       Registros locais das propostas de compra
        ├── 🛡️ defender-decisions/    Registros locais das propostas de política
        ├── 🕘 buyer-history.sqlite3  Histórico de conversa do Revendedor
        └── 🕘 defender-history.sqlite3 Histórico de conversa do Defensor
```

```mermaid
flowchart LR
    saved["Execução local<br/>SQLite e registros da rodada"] --> history["history e painel<br/>leitura pelo ID"]
    saved --> export["export<br/>seleção dos campos públicos e métricas"]
    export --> evidence["JSON de evidência"]
    evidence --> report["report<br/>linha do tempo e tabelas em Markdown"]
```

Os rótulos sintéticos de coordenação e legitimidade servem à avaliação. Os agentes recebem os sinais disponíveis ao próprio papel. A exportação pública seleciona os campos autorizados, e as métricas consideram rodadas concluídas. [Observações](src/agents/observations.py) · [Orquestração e retomada](src/agents/rounds.py) · [Exportação](src/agents/evaluation.py) · [Métricas do relatório](docs/evidence/README.md#métricas)

<a id="resultados"></a>

## 📊 8. Resultados e evidências — Trabalho 2

O repositório reúne **22 vendas e 51 rodadas concluídas** nas exportações de referência. Na comparação controlada com cinco sementes, o Revendedor propôs comprar duas unidades em ambas as políticas nos **dez pares**. D3 exigiu verificação nos **15 de 15 pedidos legítimos**. Em D1, foram **0 de 15**. Os pedidos desses dois grupos foram confirmados. [Relatório consolidado](docs/evidence/relatorio.md) · [Comparação controlada](docs/evidence/cinco-sementes/resultados.md#comparação-controlada-d1--d3)

Nas vendas com dois agentes, as sementes **23** e **71** registraram a troca de D3 para D2 e D1, respectivamente. O Revendedor passou a citar a mudança na rodada seguinte e o pedido foi confirmado diretamente. A ação e a quantidade permaneceram iguais. A análise completa discute a diferença entre mudar o checkout, mudar o sinal citado e mudar a escolha de compra. [Históricos de dois agentes](docs/evidence/cinco-sementes/resultados.md#venda-com-dois-agentes) · [Análise e limitações no T2](docs/trabalho-2.md#análise-dos-resultados)

<a id="testes-automatizados"></a>

## 🧪 9. Testes automatizados

```powershell
uv run python -m unittest
```

A suíte verifica a bilheteria e o fluxo da simulação, com decisões roteirizadas no lugar do modelo. O GitHub Actions executa a suíte e publica resultados de cobertura. [Testes no relatório do T2](docs/trabalho-2.md#testes-automatizados) · [Workflow](.github/workflows/testes.yml)
