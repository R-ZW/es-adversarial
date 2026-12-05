# Contribuições registradas no Git

A tabela aponta alterações que podem ser inspecionadas no histórico. Os exemplos do T1 identificam as partes da proposta registradas no Git. No T2, os commits ilustram os entregáveis coletivos cujo campo `Author` registra o integrante da linha. A divisão individual do trabalho exige confirmação adicional dos integrantes.

| Integrante | T1 · Alterações rastreáveis | T2 · Entregável coletivo associado a `Author` |
| --- | --- | --- |
| Beatriz Roland Machado (INARI18) | [Diagrama da superfície de ataque (a83e285)](https://github.com/R-ZW/es-adversarial/commit/a83e2851e9556efad29000f97f6bedf40a7148ed) · [métricas de observabilidade (4a85b2c)](https://github.com/R-ZW/es-adversarial/commit/4a85b2c10c8ec8a31cb9bac9e556007712fe1f47) | [Política e desfecho na observação do Revendedor (81810a5)](https://github.com/R-ZW/es-adversarial/commit/81810a5e305ab0440982cd00199df28f0bc4d266) |
| Cristhian Eduardo Kapelinski de Avila (CristhianKapelinski) | [Modelo 2 × 2 (0644fa1)](https://github.com/R-ZW/es-adversarial/commit/0644fa1ebb3d3650743a2e3c01708d67e371434d) · [referências do T1 (b218b32)](https://github.com/R-ZW/es-adversarial/commit/b218b32460a84544be4675ed24d8852d2b40b15c) | [Controles de política e compra (4cb75c9)](https://github.com/R-ZW/es-adversarial/commit/4cb75c9df084ae459e00aab0039582bc5cd8f24e) |
| Guilherme Muller Schweitzer Klauberg (guimsk) | [Modelo estático e primeira versão do diagrama (26f9a44)](https://github.com/R-ZW/es-adversarial/commit/26f9a44bf8253f6d806d038f29f4d9d0295c52d5) | [Cenário com margem de compra por seis rodadas (121b9fa)](https://github.com/R-ZW/es-adversarial/commit/121b9faa4c5022926b8629a4ef325bf3986344fc) |
| Luis Francisco Brum Gomes (chicosbg) | [Revisão das estratégias e dos payoffs (ca1dad9)](https://github.com/R-ZW/es-adversarial/commit/ca1dad9d13b0557f85d7aa07e0e47490cad933e7) · [observação, adaptação e custos (3c593ca)](https://github.com/R-ZW/es-adversarial/commit/3c593cab9df33ff4f91be042b5d37e71ac066522) | [Indicadores do Defensor por rodada (8a34c87)](https://github.com/R-ZW/es-adversarial/commit/8a34c87dc741e411803962af473ff1954c596011) |
| Reinaldo Zimmer Wendt (R-ZW) | [Diagrama de contexto (80e2eed)](https://github.com/R-ZW/es-adversarial/commit/80e2eedbd57b30b3efefefe33ac095d2effc5f52) · [rodadas e ciclo adaptativo (11b9891)](https://github.com/R-ZW/es-adversarial/commit/11b9891dde20068f9e0f6f899e201b09411b6c96) | [Medidas de distribuição, atrito e custo por rodada (4dd2e61)](https://github.com/R-ZW/es-adversarial/commit/4dd2e612a0610b3a25acfaa12d095deb27d8f53f) |

## Como conferir

Na raiz do repositório, consulte o diff e os metadados originais. O primeiro comando mostra os arquivos alterados. Os dois seguintes mostram quem aparece como autor, committer e coautor no commit.

```powershell
git show --stat 81810a5
git log -1 --no-use-mailmap --format=fuller 81810a5
git log -1 --no-use-mailmap --format="%(trailers:key=Co-authored-by)" 81810a5
git shortlog -sne HEAD
```

O `.mailmap` reúne variantes de nome usadas com o mesmo endereço e endereços `noreply` que identificam contas do GitHub já associadas aos nomes no README e no histórico. Ele altera a apresentação local dos nomes em comandos compatíveis. O commit do modelo estático é atribuído a `guimsk` no histórico e também aparece na atribuição registrada durante o T1. O endereço antigo desse commit, com formato divergente, permanece separado no mapa. [Atribuição registrada no T1](https://github.com/R-ZW/es-adversarial/commit/58a27bc459c6323a7c4106a1f4b74e43dc5cb776).
