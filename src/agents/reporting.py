"""Relatório Markdown gerado a partir das exportações do experimento."""

import json
from collections.abc import Iterable, Sequence
from html import escape
from os.path import relpath
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .evaluation import OutcomeMetrics, Ratio, summarize_outcomes

CONTROL_LABELS = {
    "none": "dois agentes",
    "defender": "defesa fixa",
    "buyer": "compra fixa",
}
STATUS_LABELS = {
    "confirmed": "confirmado",
    "awaiting_verification": "verificação",
    "in_review": "revisão",
    "refused": "recusado",
}
ACTION_LABELS = {"buy": "compra", "wait": "aguarda"}
PHASE_LABELS = {
    "buyer": "decisão do Revendedor",
    "checkout": "checkout",
    "defender": "decisão do Defensor",
    "apply_policy": "aplicação da política",
    "complete": "concluída",
}


def _cell(value: object) -> str:
    """Proteja a estrutura da tabela ao incluir dados exportados."""
    if value is None:
        return "—"
    return (
        escape(" ".join(str(value).splitlines()))
        .replace("\\", "\\\\").replace("|", "&#124;")
        .replace("[", "&#91;").replace("]", "&#93;").replace(chr(96), "&#96;")
    )


def _table(headers: Sequence[str], rows: Iterable[Sequence[object]]) -> str:
    """Apresente as linhas de dados em uma tabela Markdown."""
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join("---" for _ in headers) + " |",
    ]
    lines.extend("| " + " | ".join(map(_cell, row)) + " |" for row in rows)
    return "\n".join(lines)


def _read_export(path: Path) -> dict[str, Any]:
    """Leia uma exportação pública nos esquemas aceitos pelo relatório."""
    try:
        evidence = json.loads(path.read_text(encoding="utf-8-sig"))
    except (UnicodeError, json.JSONDecodeError) as error:
        message = f"{path}: use um JSON de exportação em UTF-8."
        raise ValueError(message) from error
    if not isinstance(evidence, dict) or evidence.get("schema_version") not in (1, 2):
        raise ValueError(f"{path}: use uma exportação no esquema 1 ou 2.")
    return evidence


def _action(row: dict[str, Any]) -> str:
    """Descreva a proposta de compra ou espera que consta no registro."""
    if row["buyer"] is None:
        return "pendente"
    decision = row["buyer"]["decision"]
    return f"{ACTION_LABELS[decision['action']]} {decision['quantity']}"


def _own_outcome(row: dict[str, Any]) -> str:
    """Mostre as etapas registradas para pedidos da conta do Revendedor."""
    outcomes = []
    for purchase in row["purchases"].values():
        if purchase["role"] == "buyer":
            initial = STATUS_LABELS[purchase["initial_status"]]
            final = STATUS_LABELS.get(purchase["status"], "pendente")
            outcomes.append(final if initial == final else f"{initial} → {final}")
    if outcomes:
        return ", ".join(outcomes)
    return "sem pedido" if row["available_after"] is not None else "pendente"


def _fraction(ratio: Ratio | None) -> str:
    """Mostre numerador e base, incluindo as medidas sem amostra."""
    if ratio is None:
        return "—"
    counts = f"{ratio['numerator']}/{ratio['denominator']}"
    if not ratio["denominator"]:
        return f"{counts} (sem amostra)"
    return counts


def _measures(metrics: OutcomeMetrics | None) -> tuple[str, ...]:
    """Selecione as razões de distribuição, atrito e gasto do relatório."""
    if metrics is None:
        return ("—",) * 10
    return tuple(map(_fraction, (
        metrics["confirmed_tickets"]["issued_units"],
        metrics["confirmed_tickets"]["coordinated_share"],
        metrics["confirmed_tickets"]["legitimate_share"],
        metrics["reviews"]["legitimate_held"],
        metrics["reviews"]["reversed"],
        metrics["verifications"]["required"],
        metrics["verifications"]["legitimate_required"],
        metrics["verifications"]["failed"],
        metrics["refusals"]["legitimate_orders"],
        metrics["payment"]["buyer_budget_used"],
    )))


def _legacy_measures(
    evidence: dict[str, Any], rows: list[dict[str, Any]], budget: int,
) -> OutcomeMetrics:
    """Calcule no esquema 1 as mesmas medidas disponíveis no esquema 2."""
    return summarize_outcomes(
        [order for row in rows for order in row["purchases"].values()],
        {
            key: label["coordinated"]
            for key, label in evidence["evaluation_labels"].items()
        },
        price_cents=evidence["config"]["price_cents"],
        buyer_budget_cents=budget,
    )


def _sections(
    label: str, evidence: dict[str, Any],
) -> tuple[list[object], list[list[object]], list[list[object]], list[object]]:
    """Monte a linha do tempo, as rodadas e o total de uma exportação."""
    rows = sorted(evidence["rounds"], key=lambda row: row["number"])
    completed = set(evidence["completed_rounds"])
    config = evidence["config"]
    legacy = evidence["schema_version"] == 1
    first_buyer = next(
        (row["buyer"] for row in rows if row["number"] == 1 and row["buyer"]),
        None,
    )
    budget = (
        first_buyer["observation"]["remaining_budget_cents"]
        if legacy and first_buyer else 0
    )
    sequence = [
        f"R{row['number']} {row['policy']} · {_action(row)}"
        for row in rows
    ]
    tail = rows[-1]["next_policy"] if rows else None
    mode = CONTROL_LABELS[config.get("control", "none")]
    timeline = [
        label, config["scenario"], config["seed"], mode,
        f"{len(completed)}/{config['round_limit']}", " → ".join(sequence), tail,
    ]

    round_rows, round_metrics = [], []
    for row in rows:
        number = row["number"]
        buyer, defender = row["buyer"], row["defender"]
        metrics = None
        if number in completed:
            metrics = (
                _legacy_measures(evidence, [row], budget)
                if legacy else row["outcome_metrics"]
            )
        round_rows.append([
            label, number, PHASE_LABELS.get(row["phase"], row["phase"]),
            row["policy"], row["available_before"], row["available_after"],
            buyer["max_purchase_quantity"] if buyer else None, _action(row),
            buyer["decision"]["signal"] if buyer else None, _own_outcome(row),
            defender["decision"]["signal"] if defender else None,
            row["next_policy"],
        ])
        round_metrics.append([label, number, *_measures(metrics)])

    if legacy:
        completed_rows = [row for row in rows if row["number"] in completed]
        totals = _legacy_measures(evidence, completed_rows, budget)
    else:
        totals = evidence["outcome_metrics"]
    total_row = [label, len(completed), *_measures(totals)]
    return timeline, round_rows, round_metrics, total_row


def _relative_link(path: Path, base: Path) -> str:
    """Monte um endereço a partir do local de leitura do relatório."""
    try:
        relative = Path(relpath(path.resolve(), base.resolve())).as_posix()
    except ValueError:
        return path.resolve().as_uri()
    return quote(relative, safe="/")


def render_report(paths: Sequence[Path], *, base: Path) -> str:
    """Consolide as exportações em Markdown sem consultar o estado local."""
    inputs, timelines, rounds, round_metrics, totals = [], [], [], [], []
    completed_total = 0
    run_ids: set[str] = set()
    for path in paths:
        evidence = _read_export(path)
        label = f"{len(inputs) + 1:02}"
        try:
            run_id = evidence["run_id"]
            if run_id in run_ids:
                raise ValueError(f"{path}: execução {run_id} repetida.")
            timeline, round_rows, by_round, total = _sections(label, evidence)
        except (AttributeError, KeyError, TypeError) as error:
            message = f"{path}: campos da exportação ausentes ou inválidos."
            raise ValueError(message) from error
        run_ids.add(run_id)
        inputs.append(
            f"- **{label}**. [{_cell(path.name)}]({_relative_link(path, base)})"
            f" · ID {_cell(run_id)} · esquema {evidence['schema_version']}."
        )
        timelines.append(timeline)
        rounds.extend(round_rows)
        round_metrics.extend(by_round)
        totals.append(total)
        completed_total += len(evidence["completed_rounds"])

    measures = (
        "Confirmados / solicitados", "Coordenados / confirmados",
        "Legítimos / confirmados", "Legítimos em revisão / pedidos legítimos",
        "Contestações aprovadas e confirmadas / revisões decididas",
        "Verificações exigidas / pedidos",
        "Legítimos verificados / pedidos legítimos", "Falhas / verificações",
        "Legítimos recusados / pedidos legítimos", "Gasto / orçamento (centavos)",
    )
    sales_label = "venda" if len(inputs) == 1 else "vendas"
    rounds_label = (
        "rodada concluída" if completed_total == 1 else "rodadas concluídas"
    )
    root = Path(__file__).resolve().parents[2]
    overview = _relative_link(root / "README.md", base)
    first_report = _relative_link(root / "docs/trabalho-1.md", base)
    second_report = _relative_link(root / "docs/trabalho-2.md", base)
    navigation = (
        f"[📖 README]({overview}) · "
        f"[📘 Trabalho 1 — Relatório completo]({first_report}) · "
        f"[📗 Trabalho 2 — Relatório completo]({second_report}) · "
        "**[📊 Relatório das rodadas](#relatório-das-rodadas-adversariais)**"
    )
    return "\n\n".join((
        "# Relatório das rodadas adversariais",
        navigation,
        f"O relatório reúne **{len(inputs)} {sales_label}** e "
        f"**{completed_total} {rounds_label}**. "
        "A origem de cada execução está no fim do relatório.",
        "## Linha do tempo",
        "A sequência mostra a política aplicada e a ação registrada em cada rodada. "
        "A escolha do Defensor ao fim do registro pode depender de uma rodada posterior "
        "para aparecer no checkout. A coluna **Concluídas / limite** usa a duração "
        "configurada da venda, que pode exceder a janela selecionada para o experimento.",
        _table(
            ("Execução", "Cenário", "Semente", "Modo", "Concluídas / limite",
             "Políticas e ações", "Política seguinte na última rodada"),
            timelines,
        ),
        "## Tabela por rodada",
        "A margem é o máximo que o Revendedor podia propor. O desfecho próprio "
        "mostra as etapas registradas do pedido. Os sinais são os identificadores "
        "citados nas propostas. O travessão indica um valor indisponível.",
        _table(
            ("Execução", "Rodada", "Fase", "Política", "Estoque inicial",
             "Estoque final", "Margem", "Ação", "Sinal do Revendedor",
             "Pedido próprio", "Sinal do Defensor", "Política seguinte"),
            rounds,
        ),
        "## Distribuição e atrito",
        "Cada célula mostra numerador/denominador. As três primeiras medidas contam "
        "unidades de ingresso. As medidas de atrito contam pedidos. Verificação de "
        "legítimos conta os pedidos que exigiram a etapa. O gasto usa centavos fictícios "
        "sobre o orçamento inicial. Um denominador zero indica ausência de amostra.",
        "### Por rodada",
        _table(("Execução", "Rodada", *measures), round_metrics),
        "### Por venda",
        _table(("Execução", "Rodadas concluídas", *measures), totals),
        "## Limitações da amostra",
        "- Cada venda tem seu próprio horizonte, cenário e controle. Os totais incluem "
        "as rodadas concluídas daquele JSON. O pareamento de execuções depende das "
        "configurações e da posição da rodada.\n"
        "- A classificação coordenada ou legítima vem dos rótulos sintéticos do "
        "avaliador. A concentração operacional disponível ao Defensor usa pedidos "
        "e participantes da venda.\n"
        "- As medidas contam etapas do checkout simulado. Tempo, abandono e custo "
        "monetário da verificação ficam fora da medição. Os sinais mostram o que cada "
        "agente citou, com a justificativa completa disponível no JSON.\n"
        "- O esquema 1 tem as medidas recalculadas a partir dos pedidos e dos rótulos "
        "exportados. O gasto nesse esquema usa o orçamento observado na abertura. "
        "O esquema 2 usa as medidas já gravadas.",
        "## Exportações consultadas",
        "\n".join(inputs),
    )) + "\n"

