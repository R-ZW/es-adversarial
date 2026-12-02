"""Interface de terminal do experimento de bilheteria."""

import json
import sqlite3
import sys
from argparse import ArgumentParser, ArgumentTypeError
from contextlib import closing
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from agents.experiment import (
    ExperimentRun,
    RoundRecord,
    load_experiment,
    read_history,
    start_experiment,
)
from agents.rounds import advance_round
from agents.scenarios import CheckoutPolicy, ExperimentConfig, Scenario
from scalper_obliterator_3000.domain.models import Event

DEFAULT_DATA = Path(__file__).resolve().parents[1] / "tmp"


def _positive(value: str) -> int:
    """Aceite uma quantidade inteira e positiva para a CLI."""
    try:
        number = int(value)
    except ValueError as error:
        raise ArgumentTypeError("Informe um inteiro positivo.") from error
    if number < 1:
        raise ArgumentTypeError("Informe um inteiro positivo.")
    return number


def _parser() -> ArgumentParser:
    """Descreva os comandos de catálogo, execução e consulta."""
    parser = ArgumentParser(description="Experimento de ingressos fictícios.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--runs-dir", type=Path)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser(
        "list-events", help="Liste o catálogo de demonstração.",
    )
    start = commands.add_parser("start", help="Inicie uma venda isolada.")
    start.add_argument("--event", required=True, help="ID do evento.")
    start.add_argument("--scenario", choices=list(Scenario), required=True)
    start.add_argument("--seed", type=int, default=42)
    start.add_argument("--policy", choices=list(CheckoutPolicy), default="D2")
    start.add_argument("--stock", type=_positive)
    start.add_argument("--rounds", type=_positive, default=4)
    start.add_argument("--steps", type=_positive, help="Rodadas por chamada.")
    resume = commands.add_parser("resume", help="Retome uma execução salva.")
    resume.add_argument("run_id")
    resume.add_argument("--steps", type=_positive)
    history = commands.add_parser("history", help="Leia o progresso salvo.")
    history.add_argument("run_id")
    history.add_argument("--json", action="store_true")
    return parser


def _catalog(data_directory: Path) -> list[Event]:
    """Leia o cadastro dos eventos de exemplo sem alterar a base de origem."""
    path = data_directory / "ticketing-demo.sqlite3"
    if not path.is_file():
        raise ValueError("Carregue os exemplos na bilheteria em modo demo.")
    uri = path.resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as connection:
        rows = connection.execute(
            """
            SELECT id, name, starts_at, price_cents, capacity, account_limit
            FROM events ORDER BY starts_at, name, id
            """
        ).fetchall()
    return [
        Event(event_id, name, datetime.fromisoformat(starts_at), price,
              capacity, account_limit)
        for event_id, name, starts_at, price, capacity, account_limit in rows
    ]


def _print_round(record: RoundRecord) -> None:
    """Mostre política, fase e estoque registrados no terminal."""
    print(
        f"Rodada {record['number']} · {record['policy']} · {record['phase']} "
        f"· estoque inicial {record['available_before']}",
        flush=True,
    )
    buyer = record["buyer"]
    if buyer is not None:
        action = buyer["decision"]
        print(f"  Revendedor {action['action']} {action['quantity']} "
              f"· {action['justification']}")
    defense = record["defender"]
    if defense is not None:
        proposal = defense["decision"]
        print(f"  Defensor {proposal['policy']} · {proposal['justification']}")
    if record["available_after"] is not None:
        print(f"  Estoque final {record['available_after']}")


def _advance(run: ExperimentRun, steps: int | None) -> None:
    """Avance por rodadas inteiras até a parada solicitada ou o limite."""
    print(f"Execução {run.session.id}", flush=True)
    count = run.round_limit if steps is None else min(steps, run.round_limit)
    for _ in range(count):
        record = advance_round(run)
        if record is None:
            print("Execução concluída.")
            break
        _print_round(record)


def main() -> int:
    """Execute o comando solicitado e indique como retomar em caso de falha."""
    args = _parser().parse_args()
    runs_directory = args.runs_dir or args.data_dir / "experiments"
    try:
        if args.command == "list-events":
            for event in _catalog(args.data_dir):
                print(f"{event.id} · {event.name} · {event.capacity} lugares")
            return 0
        if args.command == "start":
            events = {event.id: event for event in _catalog(args.data_dir)}
            if args.event not in events:
                raise ValueError("Use um ID retornado por list-events.")
            config = ExperimentConfig(
                Scenario(args.scenario), args.seed,
                CheckoutPolicy(args.policy), args.stock,
            )
            run = start_experiment(
                events[args.event], config, runs_directory, rounds=args.rounds,
            )
            _advance(run, args.steps)
            return 0

        run = load_experiment(runs_directory, args.run_id)
        if args.command == "resume":
            _advance(run, args.steps)
        else:
            history = read_history(run)
            if args.json:
                print(json.dumps({
                    "run_id": run.session.id, "round_limit": run.round_limit,
                    "config": asdict(run.session.config), "rounds": history,
                }, indent=2, ensure_ascii=False))
            else:
                print(f"Execução {run.session.id}")
                for record in history:
                    _print_round(record)
        return 0
    except (OSError, RuntimeError, ValueError, sqlite3.Error) as error:
        print(str(error), file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("Execução interrompida. Use resume com o ID exibido.",
              file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
