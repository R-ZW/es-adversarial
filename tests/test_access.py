"""Testes de senhas, autenticação e sessões da bilheteria web."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from uuid import uuid4

from scalper_obliterator_3000.application.access import (
    AccessService,
    SessionExpired,
)
from scalper_obliterator_3000.domain.access import AccessRole
from scalper_obliterator_3000.domain.models import Account
from scalper_obliterator_3000.infrastructure.web_access import (
    SQLiteWebRepository,
)

PASSWORD = "senha-bem-longa"


class AccessServiceTest(TestCase):
    """Credenciais com Argon2id e sessões guardadas no servidor."""

    def setUp(self) -> None:
        """Crie um banco temporário com o esquema da bilheteria."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        self.repository = SQLiteWebRepository(
            Path(directory.name) / "ticketing.sqlite3",
        )
        self.repository.initialize()
        self.access = AccessService(self.repository)

    def test_rejects_short_and_long_passwords(self) -> None:
        """Exija senhas de 12 a 128 caracteres no cadastro."""
        for password in ("a" * 11, "a" * 129):
            with (
                self.subTest(length=len(password)),
                self.assertRaisesRegex(ValueError, "12 a 128"),
            ):
                self.access.register_buyer("Ana", "ana", password)

    def test_authenticates_registered_buyer(self) -> None:
        """Entre com o nome normalizado e obtenha o papel de comprador."""
        self.access.register_buyer("Ana", "ana", PASSWORD)
        identity = self.access.authenticate(" ANA ", PASSWORD)
        assert identity is not None
        self.assertIs(identity.role, AccessRole.BUYER)
        self.assertEqual(identity.display_name, "Ana")
        self.assertIsNotNone(identity.account_id)

    def test_refuses_wrong_password_and_unknown_user(self) -> None:
        """Recuse senha errada, usuário inexistente e senha longa demais."""
        self.access.register_buyer("Ana", "ana", PASSWORD)
        self.assertIsNone(self.access.authenticate("ana", "senha-errada-123"))
        self.assertIsNone(self.access.authenticate("bruno", PASSWORD))
        self.assertIsNone(self.access.authenticate("ana", "a" * 129))

    def test_stores_only_the_password_hash(self) -> None:
        """Guarde o hash Argon2id em vez da senha."""
        self.access.register_buyer("Ana", "ana", PASSWORD)
        credentials = self.repository.find_credentials("ana")
        assert credentials is not None
        _, password_hash = credentials
        self.assertTrue(password_hash.startswith("$argon2id$"))
        self.assertNotIn(PASSWORD, password_hash)

    def test_allows_a_single_first_admin(self) -> None:
        """Cadastre o primeiro administrador e recuse um segundo."""
        self.access.create_first_admin("admin-local", "senha-administrativa")
        identity = self.access.authenticate(
            "admin-local", "senha-administrativa",
        )
        assert identity is not None
        self.assertIs(identity.role, AccessRole.ADMIN)
        with self.assertRaisesRegex(ValueError, "primeiro administrador"):
            self.access.create_first_admin(
                "outro-admin", "senha-administrativa",
            )

    def test_links_first_password_to_existing_buyer(self) -> None:
        """Vincule a senha a uma conta anterior uma única vez."""
        self.repository.add_account(Account(uuid4().hex, "Lia", "lia"))
        self.access.link_buyer(" LIA ", PASSWORD)
        self.assertIsNotNone(self.access.authenticate("lia", PASSWORD))
        with self.assertRaisesRegex(ValueError, "credenciais já definidas"):
            self.access.link_buyer("lia", PASSWORD)

    def test_session_rotation_invalidates_previous_token(self) -> None:
        """Troque o identificador no login e encerre o anterior."""
        self.access.register_buyer("Ana", "ana", PASSWORD)
        identity = self.access.authenticate("ana", PASSWORD)
        visitor_token, visitor = self.access.start_session(None)
        self.assertIsNone(visitor.identity)
        token, session = self.access.start_session(visitor_token, identity)
        self.assertIsNone(self.access.load_session(visitor_token))
        self.assertEqual(self.access.load_session(token), session)
        self.access.close_session(token)
        self.assertIsNone(self.access.load_session(token))
        with self.assertRaises(SessionExpired):
            self.access.start_session(token, identity)

    def test_ignores_missing_or_malformed_tokens(self) -> None:
        """Trate identificadores ausentes ou curtos como sem sessão."""
        self.assertIsNone(self.access.load_session(None))
        self.assertIsNone(self.access.load_session("curto"))
