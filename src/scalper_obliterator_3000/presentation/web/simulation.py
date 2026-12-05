"""Formulários e consulta da simulação no modo demonstração."""

from pathlib import Path

from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from agents.catalog import read_catalog
from agents.evaluation import round_decision_chain
from agents.experiment import (
    ExperimentRun,
    RoundPhase,
    RoundRecord,
    load_experiment,
    read_history,
    start_experiment,
)
from agents.rounds import advance_round, next_round_number
from agents.scenarios import (
    CheckoutPolicy,
    DecisionControl,
    ExperimentConfig,
    Scenario,
)

from ...domain.access import AccessRole
from .access import AccessPages
from .forms import form_text, positive_integer
from .simulation_evidence import (
    ORDER_LABELS,
    PHASE_LABELS,
    REFUSAL_LABELS,
    buyer_evidence,
    defender_evidence,
)

SCENARIO_LABELS = {
    Scenario.CONCENTRATED_DEMAND: "Demanda concentrada",
    Scenario.SHARED_NETWORK: "Rede compartilhada",
    Scenario.SUSTAINED_DEMAND: "Demanda em várias rodadas",
    Scenario.SIX_ROUND_DEMAND: "Demanda em seis rodadas",
}
POLICY_LABELS = {
    CheckoutPolicy.D1: "Cota por conta",
    CheckoutPolicy.D2: "Cota e revisão por rede",
    CheckoutPolicy.D3: "Revisão por rede e verificação de titular",
}
CONTROL_LABELS = {
    DecisionControl.NONE: "Dois agentes",
    DecisionControl.DEFENDER: "Defesa fixa",
    DecisionControl.BUYER: "Compra fixa",
}


class SimulationPages:
    """Abra e acompanhe execuções pelo controlador compartilhado com a CLI."""

    def __init__(
        self, access: AccessPages, catalog_database: Path,
        runs_directory: Path,
    ) -> None:
        """Receba o acesso e os caminhos do catálogo e das execuções."""
        self.access = access
        self.catalog_database = catalog_database
        self.runs_directory = runs_directory

    def show(self, request: Request) -> Response:
        """Exiba o formulário ou abra o ID informado pela administração."""
        self.access.require_role(request, AccessRole.ADMIN)
        open_id = request.query_params.get("execucao")
        if open_id is not None:
            run = self._load(open_id.strip())
            return RedirectResponse(
                request.url_for("simulation_run", run_id=run.session.id),
                status_code=303,
            )
        return self._form_page(request)

    async def create(self, request: Request) -> Response:
        """Crie uma venda isolada com os parâmetros selecionados."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        fields = {
            name: form_text(form, name).strip() for name in (
                "event_id", "scenario", "policy", "seed", "stock", "rounds",
                "control",
            )
        }
        try:
            run = await run_in_threadpool(self._create, fields)
        except ValueError as error:
            return await run_in_threadpool(
                self._form_page, request, fields=fields, error=str(error),
            )
        return RedirectResponse(
            request.url_for("simulation_run", run_id=run.session.id),
            status_code=303,
        )

    def details(self, request: Request) -> Response:
        """Renderize a rodada selecionada usando apenas o histórico salvo."""
        self.access.require_role(request, AccessRole.ADMIN)
        run = self._load(request.path_params["run_id"])
        events = read_catalog(run.session.repository.database_path)
        if len(events) != 1:
            raise HTTPException(404, "Evento da simulação indisponível.")
        history = read_history(run)
        record = _selected_round(history, request.query_params.get("rodada"))
        next_number = next_round_number(history)
        previous = _adjacent_round(history, record, -1)
        chain = round_decision_chain(
            record, events[0].name, previous=previous,
            following=_adjacent_round(history, record, 1),
        ) if record is not None else None
        return self.access.page(
            request, "simulation/run.html",
            {
                "run": run,
                "event": events[0],
                "history": history,
                "record": record,
                "previous": previous,
                "decision_chain": chain,
                "display_number": next_number,
                "can_advance": next_number <= run.round_limit,
                "is_pending": bool(history) and (
                    history[-1]["phase"] != RoundPhase.COMPLETE
                ),
                "completed_count": sum(
                    entry["phase"] == RoundPhase.COMPLETE for entry in history
                ),
                "purchase_count": sum(
                    len(entry["purchases"]) for entry in history
                ),
                "order_rounds": {
                    order_id: entry["number"] for entry in history
                    for order_id in entry["purchases"]
                },
                "participants": {
                    item.account_id: (index, item.evaluation)
                    for index, item in enumerate(run.session.participants, 1)
                },
                "phase_labels": PHASE_LABELS,
                "order_labels": ORDER_LABELS,
                "refusal_labels": REFUSAL_LABELS,
                "scenario_labels": SCENARIO_LABELS,
                "policy_labels": POLICY_LABELS,
                "control_labels": CONTROL_LABELS,
                "buyer_evidence": buyer_evidence,
                "defender_evidence": defender_evidence,
                "advance_result": request.query_params.get("resultado"),
            },
        )

    async def advance(self, request: Request) -> Response:
        """Avance uma única rodada e redirecione para o estado registrado."""
        await run_in_threadpool(
            self.access.require_role, request, AccessRole.ADMIN,
        )
        form = await self.access.verified_form(request)
        run = await run_in_threadpool(
            self._load, request.path_params["run_id"],
        )
        destination = request.url_for("simulation_run", run_id=run.session.id)
        try:
            expected = positive_integer(form_text(form, "number"), "A rodada")
            await run_in_threadpool(
                advance_round, run, expected_number=expected,
            )
        except RuntimeError:
            return RedirectResponse(
                destination.include_query_params(resultado="provedor"),
                status_code=303,
            )
        except ValueError:
            destination = destination.include_query_params(resultado="estado")
        return RedirectResponse(destination, status_code=303)

    def _form_page(
        self, request: Request, *, fields: dict[str, str] | None = None,
        error: str | None = None,
    ) -> Response:
        """Exiba o catálogo e preserve os valores após uma entrada inválida."""
        return self.access.page(
            request, "simulation/setup.html",
            {
                "events": read_catalog(self.catalog_database),
                "scenario_labels": SCENARIO_LABELS,
                "policy_labels": POLICY_LABELS,
                "control_labels": CONTROL_LABELS,
                "fields": fields if fields is not None else {
                    "scenario": Scenario.SHARED_NETWORK, "policy": "D2",
                    "seed": "42", "rounds": "",
                    "control": DecisionControl.NONE,
                },
                "error": error,
            },
            status_code=422 if error else 200,
        )

    def _create(self, fields: dict[str, str]) -> ExperimentRun:
        """Valide os parâmetros e reutilize a criação de execução da CLI."""
        events = read_catalog(self.catalog_database)
        event = next(
            (item for item in events if item.id == fields["event_id"]), None,
        )
        if event is None:
            raise ValueError("Selecione um evento do catálogo.")
        if fields["scenario"] not in SCENARIO_LABELS:
            raise ValueError("Selecione um cenário disponível.")
        if fields["policy"] not in POLICY_LABELS:
            raise ValueError("Selecione D1, D2 ou D3.")
        control = fields["control"] or DecisionControl.NONE
        if control not in CONTROL_LABELS:
            raise ValueError("Selecione um controle experimental disponível.")
        try:
            seed = int(fields["seed"])
        except ValueError as error:
            raise ValueError("Informe uma semente inteira.") from error
        stock = (
            positive_integer(fields["stock"], "O estoque inicial")
            if fields["stock"] else None
        )
        config = ExperimentConfig(
            Scenario(fields["scenario"]), seed,
            CheckoutPolicy(fields["policy"]), stock, DecisionControl(control),
        )
        rounds = (
            positive_integer(fields["rounds"], "O limite de rodadas")
            if fields["rounds"] else None
        )
        return start_experiment(
            event, config, self.runs_directory, rounds=rounds,
        )

    def _load(self, run_id: str) -> ExperimentRun:
        """Reabra somente uma execução identificada no diretório esperado."""
        try:
            return load_experiment(self.runs_directory, run_id)
        except (OSError, ValueError) as error:
            raise HTTPException(404, "Execução não encontrada.") from error


def _selected_round(
    history: list[RoundRecord], requested: str | None,
) -> RoundRecord | None:
    """Selecione a rodada solicitada ou exiba a última gravada."""
    if requested is None:
        return history[-1] if history else None
    for entry in history:
        if str(entry["number"]) == requested:
            return entry
    raise HTTPException(404, "Rodada não encontrada.")


def _adjacent_round(
    history: list[RoundRecord], record: RoundRecord | None, offset: int,
) -> RoundRecord | None:
    """Localize a rodada vizinha pelo número registrado."""
    if record is None:
        return None
    expected = record["number"] + offset
    return next(
        (entry for entry in history if entry["number"] == expected),
        None,
    )
