"""Testes da janela de entrada e dos códigos rotativos do QR."""

from datetime import UTC, datetime, timedelta, timezone
from unittest import TestCase

from scalper_obliterator_3000.domain.admissions import (
    QR_ROTATION_SECONDS,
    admission_window,
    parse_presentation,
    presentation_expiry,
    presentation_slot,
    sign_presentation,
)

BRASILIA = timezone(timedelta(hours=-3))
ROTATION = timedelta(seconds=QR_ROTATION_SECONDS)
TICKET_ID = "0123456789abcdef0123456789abcdef"
KEY = b"k" * 32


class AdmissionWindowTest(TestCase):
    """Período em que o QR fica disponível ao titular."""

    def test_opens_and_closes_thirty_minutes_around_start(self) -> None:
        """Abra 30 minutos antes e feche 30 minutos depois, em UTC."""
        opens_at, closes_at = admission_window(
            datetime(2026, 12, 6, 19, 0, tzinfo=BRASILIA),
        )
        self.assertEqual(opens_at, datetime(2026, 12, 6, 21, 30, tzinfo=UTC))
        self.assertEqual(closes_at, datetime(2026, 12, 6, 22, 30, tzinfo=UTC))
        self.assertEqual(opens_at.utcoffset(), timedelta(0))


class RotationTest(TestCase):
    """Troca do código a cada intervalo de rotação."""

    instant = datetime(2026, 12, 6, 22, 0, tzinfo=UTC)

    def test_keeps_slot_until_next_rotation(self) -> None:
        """Mantenha o intervalo durante a rotação e avance no seguinte."""
        slot = presentation_slot(self.instant)
        almost = self.instant + ROTATION - timedelta(seconds=1)
        self.assertEqual(presentation_slot(almost), slot)
        self.assertEqual(presentation_slot(self.instant + ROTATION), slot + 1)

    def test_code_expires_at_rotation_or_window_end(self) -> None:
        """Encerre o código na próxima rotação ou no fim da janela."""
        slot = presentation_slot(self.instant)
        far_end = self.instant + timedelta(hours=1)
        near_end = self.instant + timedelta(seconds=10)
        self.assertEqual(
            presentation_expiry(slot, far_end), self.instant + ROTATION,
        )
        self.assertEqual(presentation_expiry(slot, near_end), near_end)


class SignatureTest(TestCase):
    """Assinatura que liga o código ao ingresso, ao titular e ao intervalo."""

    def test_signature_is_stable_for_same_inputs(self) -> None:
        """Gere a mesma assinatura hexadecimal para os mesmos dados."""
        signature = sign_presentation(KEY, TICKET_ID, "conta-1", 10)
        self.assertEqual(
            signature, sign_presentation(KEY, TICKET_ID, "conta-1", 10),
        )
        self.assertRegex(signature, r"^[0-9a-f]{64}$")

    def test_signature_changes_with_holder_slot_or_key(self) -> None:
        """Mude a assinatura quando muda o titular, o intervalo ou a chave."""
        signature = sign_presentation(KEY, TICKET_ID, "conta-1", 10)
        variations = (
            sign_presentation(KEY, TICKET_ID, "conta-2", 10),
            sign_presentation(KEY, TICKET_ID, "conta-1", 11),
            sign_presentation(b"x" * 32, TICKET_ID, "conta-1", 10),
        )
        for variation in variations:
            with self.subTest(variation=variation):
                self.assertNotEqual(signature, variation)


class ParsePresentationTest(TestCase):
    """Leitura do texto exibido sob o QR da carteira."""

    signature = sign_presentation(KEY, TICKET_ID, "conta-1", 1234)

    def test_reads_code_issued_by_wallet(self) -> None:
        """Recupere ingresso, intervalo e assinatura do código copiado."""
        code = f"v1.{TICKET_ID}.1234.{self.signature}"
        self.assertEqual(
            parse_presentation(f"  {code}\n"),
            (TICKET_ID, 1234, self.signature),
        )

    def test_rejects_malformed_codes(self) -> None:
        """Recuse versão, tamanhos, maiúsculas e intervalo fora do formato."""
        codes = (
            "",
            f"v2.{TICKET_ID}.1.{self.signature}",
            f"v1.{TICKET_ID[:-1]}.1.{self.signature}",
            f"v1.{TICKET_ID}.1.{self.signature[:-1]}",
            f"v1.{TICKET_ID.upper()}.1.{self.signature}",
            f"v1.{TICKET_ID}.abc.{self.signature}",
        )
        for code in codes:
            with self.subTest(code=code), self.assertRaises(ValueError):
                parse_presentation(code)
