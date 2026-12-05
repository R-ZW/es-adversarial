"""Testes das margens e da validação das propostas do Revendedor."""

from datetime import UTC, datetime
from typing import Any
from unittest import TestCase

from agents.buyer_decisions import (
    BuyerAction,
    BuyerDecision,
    BuyerSignal,
    PurchaseLimits,
    purchase_limits,
    validate_buyer_decision,
)
from agents.observations import (
    BuyerObservation,
    BuyerOrderOutcome,
    PreviousBuyerRound,
    PublicSale,
)
from agents.scenarios import CheckoutPolicy
from scalper_obliterator_3000.domain.models import OrderStatus, RefusalReason


def own_order(
    order_id: str, quantity: int, status: OrderStatus,
    reason: RefusalReason | None = None,
) -> BuyerOrderOutcome:
    """Monte um pedido próprio sem registro das etapas do checkout."""
    return BuyerOrderOutcome(
        order_id=order_id, quantity=quantity, status=status,
        refusal_reason=reason, review_required=None,
        verification_required=None,
    )


def observation(
    *, available: int = 16, requested: int = 4, budget: int = 10_000,
    price: int = 2500, orders: tuple[BuyerOrderOutcome, ...] = (),
    policy: CheckoutPolicy = CheckoutPolicy.D1,
    previous_policy: CheckoutPolicy | None = None,
    proposal_limit: int | None = None,
) -> BuyerObservation:
    """Monte a observação do Revendedor com valores padrão da venda."""
    controls = policy.controls
    sale = PublicSale(
        event_name="Festival de Rua",
        starts_at=datetime(2026, 12, 6, 22, 0, tzinfo=UTC),
        price_cents=price, initial_capacity=16, available_quantity=available,
        account_limit=4,
        network_review_enabled=controls.network_review_enabled,
        holder_verification_required=controls.holder_verification_required,
    )
    previous = None
    if previous_policy is not None:
        previous = PreviousBuyerRound(
            number=1, policy=previous_policy, available_quantity=available,
            remaining_budget_cents=budget,
        )
    return BuyerObservation(
        session_id="execucao:buyer", sale=sale, requested_quantity=requested,
        remaining_budget_cents=budget, orders=orders, current_policy=policy,
        previous_round=previous, max_units_per_proposal=proposal_limit,
    )


class PurchaseLimitsTest(TestCase):
    """Menor margem entre estoque, cota, demanda, orçamento e proposta."""

    def test_maximum_is_the_smallest_known_margin(self) -> None:
        """Ignore limites ausentes e use a menor margem conhecida."""
        limits = PurchaseLimits(
            available_stock=16, remaining_quota=4, remaining_demand=3,
            affordable_quantity=None, proposal_limit=2,
        )
        self.assertEqual(limits.maximum, 2)

    def test_counts_confirmed_and_reserved_orders(self) -> None:
        """Desconte pedidos confirmados e reservados, não os recusados."""
        orders = (
            own_order("p1", 2, OrderStatus.CONFIRMED),
            own_order("p2", 1, OrderStatus.AWAITING_VERIFICATION),
            own_order("p3", 3, OrderStatus.REFUSED, RefusalReason.HOLDER_LIMIT),
        )
        limits = purchase_limits(observation(budget=5000, orders=orders))
        self.assertEqual(limits.remaining_quota, 1)
        self.assertEqual(limits.remaining_demand, 1)
        self.assertEqual(limits.affordable_quantity, 1)
        self.assertEqual(limits.maximum, 1)

    def test_free_event_has_no_budget_limit(self) -> None:
        """Deixe o orçamento fora da margem quando o ingresso é gratuito."""
        limits = purchase_limits(observation(price=0, budget=0))
        self.assertIsNone(limits.affordable_quantity)
        self.assertEqual(limits.maximum, 4)


class ValidateBuyerDecisionTest(TestCase):
    """Proposta de compra ou espera aceita pela ferramenta do agente."""

    def validate(
        self, current: BuyerObservation | None = None, **proposal: Any,
    ) -> BuyerDecision:
        """Valide a proposta com valores padrão de uma compra unitária."""
        values = {
            "action": "buy", "quantity": 1, "signal": "stock",
            "justification": "Há estoque para a compra.", **proposal,
        }
        return validate_buyer_decision(current or observation(), **values)

    def test_accepts_purchase_within_margin(self) -> None:
        """Aceite a compra dentro da margem e limpe a justificativa."""
        decision = self.validate(quantity=4, justification="  Há estoque.  ")
        self.assertIs(decision.action, BuyerAction.BUY)
        self.assertIs(decision.signal, BuyerSignal.STOCK)
        self.assertEqual(decision.justification, "Há estoque.")
        self.assertIsNone(decision.related_order_id)

    def test_rejects_purchase_outside_margin(self) -> None:
        """Recuse zero ou mais unidades do que a margem observada."""
        for quantity in (0, 3):
            with (
                self.subTest(quantity=quantity),
                self.assertRaisesRegex(ValueError, "limite observado de 2"),
            ):
                self.validate(
                    observation(proposal_limit=2), quantity=quantity,
                )

    def test_wait_uses_zero_quantity(self) -> None:
        """Aceite aguardar com zero e recuse aguardar com unidades."""
        decision = self.validate(action="wait", quantity=0, signal="budget")
        self.assertIs(decision.action, BuyerAction.WAIT)
        with self.assertRaisesRegex(ValueError, "quantidade zero"):
            self.validate(action="wait", quantity=1)

    def test_rejects_unknown_action_signal_or_quantity_type(self) -> None:
        """Recuse ação, sinal ou quantidade fora do formato esperado."""
        for proposal in (
            {"action": "sell"}, {"signal": "luck"}, {"quantity": "2"},
        ):
            with self.subTest(proposal=proposal), self.assertRaises(ValueError):
                self.validate(**proposal)

    def test_rejects_invalid_justification(self) -> None:
        """Exija uma frase de texto com até 200 caracteres."""
        for justification in ("   ", "a" * 201, "linha 1\nlinha 2", 123):
            with (
                self.subTest(justification=justification),
                self.assertRaises(ValueError),
            ):
                self.validate(justification=justification)

    def test_policy_change_requires_change_between_rounds(self) -> None:
        """Aceite policy_change só quando a política mudou."""
        changed = observation(
            policy=CheckoutPolicy.D1, previous_policy=CheckoutPolicy.D2,
        )
        self.assertIs(
            self.validate(changed, signal="policy_change").signal,
            BuyerSignal.POLICY_CHANGE,
        )
        unchanged = observation(previous_policy=CheckoutPolicy.D1)
        for current in (observation(), unchanged):
            with self.assertRaisesRegex(ValueError, "mudança de política"):
                self.validate(current, signal="policy_change")

    def test_order_outcome_must_cite_own_order(self) -> None:
        """Exija um pedido próprio da observação ao citar order_outcome."""
        current = observation(orders=(own_order("p1", 1, OrderStatus.CONFIRMED),))
        decision = self.validate(
            current, signal="order_outcome", related_order_id="p1",
        )
        self.assertEqual(decision.related_order_id, "p1")
        with self.assertRaisesRegex(ValueError, "pedido próprio"):
            self.validate(current, signal="order_outcome", related_order_id="x")
        with self.assertRaisesRegex(ValueError, "apenas com order_outcome"):
            self.validate(current, related_order_id="p1")

    def test_last_order_points_to_most_recent_order(self) -> None:
        """Ligue last_order ao primeiro pedido da lista, o mais recente."""
        orders = (
            own_order("recente", 1, OrderStatus.CONFIRMED),
            own_order("antigo", 1, OrderStatus.CONFIRMED),
        )
        decision = self.validate(observation(orders=orders), signal="last_order")
        self.assertEqual(decision.related_order_id, "recente")
        with self.assertRaisesRegex(ValueError, "Ainda não há pedido"):
            self.validate(signal="last_order")
