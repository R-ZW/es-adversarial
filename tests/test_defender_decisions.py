"""Testes dos indicadores e da validação das propostas do Defensor."""

from dataclasses import asdict
from datetime import UTC, datetime
from typing import Any
from unittest import TestCase

from agents.defender_decisions import (
    DefenderDecision,
    DefenderSignal,
    DefenderSignalScope,
    defender_signal_order_ids,
    summarize_indicators,
    validate_defender_decision,
)
from agents.observations import (
    DefenderObservation,
    DefenderOrder,
    DefenderRoundContext,
    OrderOutcome,
    PublicSale,
    ReviewSignal,
)
from agents.scenarios import CheckoutPolicy
from scalper_obliterator_3000.domain.models import (
    OrderStatus,
    RefusalReason,
    ReviewDecision,
)

SALE = PublicSale(
    event_name="Festival de Rua",
    starts_at=datetime(2026, 12, 6, 22, 0, tzinfo=UTC),
    price_cents=2500, initial_capacity=16, available_quantity=9,
    account_limit=4, network_review_enabled=True,
    holder_verification_required=False,
)
APPROVED_APPEAL = ReviewSignal(
    "p1", has_appeal=True, decision=ReviewDecision.APPROVE,
)
PENDING_REVIEW = ReviewSignal("p1", has_appeal=False, decision=None)


def attempt(
    participant: str, order_id: str, quantity: int, status: OrderStatus,
    reason: RefusalReason | None = None, review: ReviewSignal | None = None,
) -> DefenderOrder:
    """Monte uma tentativa observada pelo Defensor."""
    return DefenderOrder(
        participant, OrderOutcome(order_id, quantity, status, reason), review,
    )


ORDERS = (
    attempt("revendedor", "p1", 3, OrderStatus.CONFIRMED),
    attempt("ana", "p2", 1, OrderStatus.CONFIRMED, review=APPROVED_APPEAL),
    attempt("bruno", "p3", 1, OrderStatus.IN_REVIEW, review=PENDING_REVIEW),
    attempt(
        "lia", "p4", 2, OrderStatus.REFUSED, RefusalReason.VERIFICATION_FAILED,
    ),
    attempt(
        "revendedor", "p5", 2, OrderStatus.REFUSED,
        RefusalReason.ACCOUNT_LIMIT,
    ),
)


def observation(
    orders: tuple[DefenderOrder, ...] = ORDERS,
    round_context: DefenderRoundContext | None = None,
) -> DefenderObservation:
    """Monte a observação da venda depois do checkout da rodada."""
    return DefenderObservation(
        session_id="execucao:defender", sale=SALE, reserved_quantity=0,
        sold_quantity=7, verification_count=2, orders=orders,
        simultaneous_network_groups=1, round_context=round_context,
    )


def validate(
    current: DefenderObservation, signal: str,
    scope: str = DefenderSignalScope.CUMULATIVE, policy: str = "D2",
) -> DefenderDecision:
    """Valide uma proposta com justificativa padrão."""
    return validate_defender_decision(
        observation=current, policy=policy, signal=signal,
        justification="Indicador observado na venda.", signal_scope=scope,
    )


class SummarizeIndicatorsTest(TestCase):
    """Indicadores acumulados e da rodada calculados pelo controlador."""

    def test_counts_concentration_reviews_and_refusals(self) -> None:
        """Conte concentração, revisões, contestações e falhas de verificação."""
        indicators = summarize_indicators(observation())
        self.assertEqual(indicators.confirmed_quantity, 4)
        self.assertEqual(indicators.largest_participant_quantity, 3)
        self.assertEqual(indicators.review_count, 2)
        self.assertEqual(indicators.pending_review_count, 1)
        self.assertEqual(indicators.approved_appeal_count, 1)
        self.assertEqual(indicators.order_count, 5)
        self.assertEqual(indicators.verification_refusal_count, 1)
        self.assertIsNone(indicators.round_counts)

    def test_round_counts_use_only_orders_of_the_round(self) -> None:
        """Separe os pedidos processados na rodada do acumulado da venda."""
        context = DefenderRoundContext(
            order_ids=("p3", "p4"), verification_count=1,
            simultaneous_network_groups=None,
        )
        indicators = summarize_indicators(observation(round_context=context))
        round_counts = indicators.round_counts
        assert round_counts is not None
        self.assertEqual(round_counts.order_count, 2)
        self.assertEqual(round_counts.confirmed_quantity, 0)
        self.assertEqual(round_counts.approved_appeal_count, 0)
        self.assertEqual(round_counts.verification_refusal_count, 1)
        self.assertEqual(indicators.order_count, 5)


class ValidateDefenderDecisionTest(TestCase):
    """Proposta de política aceita pela ferramenta do Defensor."""

    def test_records_values_of_the_cited_signal(self) -> None:
        """Guarde os números que sustentam o sinal citado."""
        decision = validate(observation(), "concentration", policy="D3")
        self.assertIs(decision.policy, CheckoutPolicy.D3)
        self.assertIs(decision.signal, DefenderSignal.CONCENTRATION)
        self.assertEqual(
            decision.observed_values,
            {"largest_participant_quantity": 3, "confirmed_quantity": 4},
        )

    def test_rejects_policy_outside_the_experiment(self) -> None:
        """Recuse D4, que fica fora das políticas de checkout simuladas."""
        with self.assertRaisesRegex(ValueError, "D1–D3"):
            validate(observation(), "stock", policy="D4")

    def test_rejects_signal_without_occurrence(self) -> None:
        """Recuse citar concentração quando nada foi confirmado."""
        with self.assertRaisesRegex(ValueError, "não tem ocorrência"):
            validate(observation(orders=()), "concentration")

    def test_stock_and_volume_can_be_cited_with_zero(self) -> None:
        """Permita citar estoque e volume mesmo sem pedidos."""
        empty = observation(orders=())
        self.assertEqual(
            validate(empty, "stock").observed_values, {"available_quantity": 9},
        )
        self.assertEqual(
            validate(empty, "order_volume").observed_values, {"order_count": 0},
        )

    def test_round_scope_requires_round_context(self) -> None:
        """Recuse o recorte da rodada quando ele não foi registrado."""
        with self.assertRaisesRegex(ValueError, "indicadores da rodada"):
            validate(observation(), "stock", scope="round")

    def test_occurrence_is_cited_only_in_its_scope(self) -> None:
        """Recuse citar na rodada uma aprovação que só está no acumulado."""
        context = DefenderRoundContext(
            order_ids=("p1",), verification_count=0,
            simultaneous_network_groups=None,
        )
        current = observation(round_context=context)
        self.assertEqual(
            validate(current, "approved_appeals").observed_values,
            {"approved_appeal_count": 1, "review_count": 2},
        )
        with self.assertRaisesRegex(ValueError, "não tem ocorrência"):
            validate(current, "approved_appeals", scope="round")

    def test_rejects_invalid_justification(self) -> None:
        """Exija uma frase de texto com até 200 caracteres."""
        for justification in ("", "a" * 201, "linha 1\nlinha 2"):
            with self.subTest(justification=justification):
                with self.assertRaises(ValueError):
                    validate_defender_decision(
                        observation=observation(), policy="D2",
                        signal="stock", justification=justification,
                    )


class SignalOrderIdsTest(TestCase):
    """Pedidos que sustentam o sinal citado no registro salvo."""

    def record(self, signal: str) -> dict[str, Any]:
        """Monte o registro salvo de uma decisão com o sinal informado."""
        decision = validate(observation(), signal)
        return {
            "decision": asdict(decision),
            "observation": asdict(observation()),
        }

    def test_lists_orders_behind_review_signals(self) -> None:
        """Aponte os pedidos revisados e o pedido com contestação aprovada."""
        self.assertEqual(
            defender_signal_order_ids(self.record("network_reviews")),
            ("p2", "p3"),
        )
        self.assertEqual(
            defender_signal_order_ids(self.record("approved_appeals")), ("p2",),
        )
        self.assertEqual(
            defender_signal_order_ids(self.record("verification_refusals")),
            ("p4",),
        )

    def test_aggregate_signals_have_no_order_ids(self) -> None:
        """Não associe pedidos a sinais agregados como a concentração."""
        self.assertEqual(
            defender_signal_order_ids(self.record("concentration")), (),
        )
