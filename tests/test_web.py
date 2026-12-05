"""Testes das rotas públicas e da proteção dos formulários da web."""

import re
import warnings
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from scalper_obliterator_3000.presentation.web.app import WebMode, create_app

with warnings.catch_warnings():
    warnings.filterwarnings("ignore", message=r".*starlette\.testclient")
    from starlette.testclient import TestClient

CSRF_FIELD = re.compile(r'name="csrf_token" value="([^"]+)"')


class WebTestCase(TestCase):
    """Base que sobe a aplicação em um diretório de dados temporário."""

    mode = WebMode.DEMO

    def setUp(self) -> None:
        """Inicie a aplicação com o ciclo de vida do Starlette."""
        directory = TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(directory.cleanup)
        app = create_app(self.mode, Path(directory.name))
        self.client = self.enterContext(
            TestClient(app, base_url="http://127.0.0.1"),
        )

    def csrf_token(self, path: str = "/") -> str:
        """Abra a página e leia o token do formulário."""
        response = self.client.get(path)
        self.assertEqual(response.status_code, 200)
        match = CSRF_FIELD.search(response.text)
        assert match is not None
        return match.group(1)


class DemoCatalogTest(WebTestCase):
    """Catálogo e carga dos exemplos no modo demonstração."""

    def test_catalog_starts_visitor_session(self) -> None:
        """Abra o catálogo com sessão de visitante e sem cache."""
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["cache-control"], "no-store")
        self.assertIn("ticketing-demo-session", self.client.cookies)
        self.assertIn("Carregar exemplos", response.text)

    def test_session_cookie_is_http_only(self) -> None:
        """Esconda o identificador da sessão dos scripts da página."""
        cookie = self.client.get("/").headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=lax", cookie)

    def test_loads_examples_once(self) -> None:
        """Carregue D2 e D3 e informe quando já estavam disponíveis."""
        token = self.csrf_token()
        first = self.client.post(
            "/demo/exemplos", data={"csrf_token": token},
            follow_redirects=False,
        )
        self.assertEqual(first.status_code, 303)
        self.assertTrue(first.headers["location"].endswith("examples=loaded"))
        again = self.client.post(
            "/demo/exemplos", data={"csrf_token": token},
            follow_redirects=False,
        )
        self.assertTrue(again.headers["location"].endswith("examples=existing"))
        catalog = self.client.get("/").text
        self.assertIn("Festival de Rua · Demo D2", catalog)
        self.assertIn("Festival de Rua · Demo D3", catalog)


class FormProtectionTest(WebTestCase):
    """Token de formulário, tipo de conteúdo e hosts aceitos."""

    def test_refuses_form_with_wrong_token(self) -> None:
        """Recuse o envio com um token diferente do da sessão."""
        self.csrf_token()
        response = self.client.post(
            "/demo/exemplos", data={"csrf_token": "outro-token"},
        )
        self.assertEqual(response.status_code, 403)

    def test_refuses_form_without_session(self) -> None:
        """Recuse o envio de quem ainda não abriu a página."""
        response = self.client.post(
            "/demo/exemplos", data={"csrf_token": "qualquer"},
        )
        self.assertEqual(response.status_code, 403)

    def test_refuses_unexpected_content_type(self) -> None:
        """Aceite somente formulários codificados na URL."""
        token = self.csrf_token()
        response = self.client.post(
            "/demo/exemplos", json={"csrf_token": token},
        )
        self.assertEqual(response.status_code, 415)

    def test_rejects_unknown_host(self) -> None:
        """Recuse requisições para um host fora da lista permitida."""
        response = self.client.get("/", headers={"host": "malicioso.example"})
        self.assertEqual(response.status_code, 400)


class DemoAccessTest(WebTestCase):
    """Seleção de perfil e áreas restritas da demonstração."""

    def test_admin_area_redirects_visitor_to_profiles(self) -> None:
        """Mande o visitante escolher um perfil antes da administração."""
        response = self.client.get("/administracao", follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        self.assertTrue(response.headers["location"].endswith("/demo/acesso"))

    def test_admin_profile_opens_admin_area(self) -> None:
        """Abra a administração depois de escolher esse perfil."""
        token = self.csrf_token("/demo/acesso")
        response = self.client.post(
            "/demo/acesso", data={"csrf_token": token, "profile": "admin"},
            follow_redirects=False,
        )
        self.assertEqual(response.status_code, 303)
        self.assertEqual(self.client.get("/administracao").status_code, 200)

    def test_rejects_unknown_profile(self) -> None:
        """Recuse um perfil que não está na lista de contas."""
        token = self.csrf_token("/demo/acesso")
        response = self.client.post(
            "/demo/acesso", data={"csrf_token": token, "profile": "intruso"},
        )
        self.assertEqual(response.status_code, 422)


class SecurityHeadersTest(WebTestCase):
    """Cabeçalhos de segurança presentes em todas as respostas."""

    expected = {
        "x-content-type-options": "nosniff",
        "x-frame-options": "DENY",
        "referrer-policy": "same-origin",
    }

    def test_pages_cannot_be_framed_by_other_sites(self) -> None:
        """Envie os cabeçalhos na página, no erro e no arquivo estático."""
        paths = ("/", "/pagina-inexistente", "/static/bilheteria.css")
        for path in paths:
            response = self.client.get(path)
            for name, value in self.expected.items():
                with self.subTest(path=path, header=name):
                    self.assertEqual(response.headers.get(name), value)


class RealModeRoutesTest(WebTestCase):
    """Rotas disponíveis apenas em cada modo."""

    mode = WebMode.REAL

    def test_real_mode_offers_sign_in(self) -> None:
        """Ofereça login e cadastro no modo real."""
        self.assertEqual(self.client.get("/entrar").status_code, 200)
        self.assertEqual(self.client.get("/cadastro").status_code, 200)

    def test_real_mode_hides_demo_routes(self) -> None:
        """Não exponha seleção de perfil nem simulação no modo real."""
        self.assertEqual(self.client.get("/demo/acesso").status_code, 404)
        self.assertEqual(self.client.get("/simulacao").status_code, 404)
