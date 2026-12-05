"""Inicie a interface web local da bilheteria."""

from argparse import ArgumentParser, ArgumentTypeError
from getpass import GetPassWarning, getpass
from ipaddress import ip_network
from pathlib import Path
from re import fullmatch
from warnings import catch_warnings, simplefilter

import uvicorn

from scalper_obliterator_3000.application.access import AccessService
from scalper_obliterator_3000.infrastructure.web_access import (
    SQLiteWebRepository,
)
from scalper_obliterator_3000.presentation.web.app import (
    WebMode,
    create_app,
    database_path,
)


def main() -> None:
    """Leia as opções de execução e inicie o servidor web."""
    parser = ArgumentParser(description="Interface web da bilheteria.")
    parser.add_argument(
        "--mode",
        type=WebMode,
        choices=list(WebMode),
        default=WebMode.REAL,
        help="Modo da bilheteria (padrão: real).",
    )
    parser.add_argument(
        "--host", default="127.0.0.1",
        help="Endereço em que o servidor escuta (padrão: 127.0.0.1).",
    )
    parser.add_argument(
        "--port", type=port_number, default=8000,
        help="Porta local do servidor (padrão: 8000).",
    )
    parser.add_argument(
        "--allowed-host", action="append", type=allowed_hostname, default=[],
        metavar="NOME_OU_IPV4",
        help="Nome ou IPv4 adicional para acessar a aplicação na rede.",
    )
    parser.add_argument(
        "--ssl-certfile", type=Path, help="Certificado HTTPS em formato PEM.",
    )
    parser.add_argument(
        "--ssl-keyfile", type=Path, help="Chave privada HTTPS em formato PEM.",
    )
    parser.add_argument(
        "--trusted-proxy", action="append", type=trusted_proxy_network,
        metavar="IP_OU_CIDR", default=[],
        help="IP ou rede de um proxy confiável. Pode ser repetido.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "tmp",
        help="Diretório dos bancos SQLite (padrão: tmp do repositório).",
    )
    parser.add_argument(
        "--runs-dir", type=Path,
        help="Execuções da simulação (padrão: subdiretório experiments).",
    )
    credential_options = parser.add_mutually_exclusive_group()
    credential_options.add_argument(
        "--init-admin", metavar="USUÁRIO",
        help="Cadastre o primeiro administrador no banco real.",
    )
    credential_options.add_argument(
        "--link-buyer", metavar="USUÁRIO",
        help="Defina a primeira senha de um comprador já cadastrado.",
    )
    options = parser.parse_args()
    create_admin = options.init_admin is not None
    username = options.init_admin if create_admin else options.link_buyer
    if username is not None:
        if options.mode is not WebMode.REAL:
            parser.error("A configuração de credenciais usa o modo real.")
        try:
            configure_credentials(
                options.data_dir, username, create_admin=create_admin,
            )
        except (ValueError, EOFError, GetPassWarning) as error:
            parser.exit(1, f"Credenciais não configuradas. {error}\n")
        return
    if bool(options.ssl_certfile) != bool(options.ssl_keyfile):
        parser.error("Informe --ssl-certfile e --ssl-keyfile juntos.")
    app = create_app(
        options.mode, options.data_dir,
        allowed_hosts=tuple(options.allowed_host),
        runs_directory=options.runs_dir,
    )
    uvicorn.run(
        app, host=options.host, port=options.port,
        ssl_certfile=options.ssl_certfile, ssl_keyfile=options.ssl_keyfile,
        proxy_headers=bool(options.trusted_proxy),
        forwarded_allow_ips=options.trusted_proxy,
    )


def port_number(value: str) -> int:
    """Aceite somente portas TCP entre 1 e 65535."""
    if not fullmatch(r"[0-9]{1,5}", value) or not 1 <= int(value) <= 65535:
        raise ArgumentTypeError("Informe uma porta entre 1 e 65535.")
    return int(value)


def allowed_hostname(value: str) -> str:
    """Aceite um nome de host ou IPv4 sem esquema, porta ou curinga."""
    label = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
    hostname = value.lower()
    if len(hostname) > 253 or not fullmatch(
        rf"{label}(?:\.{label})*", hostname,
    ):
        raise ArgumentTypeError("Informe apenas o nome do host ou IPv4.")
    return hostname


def trusted_proxy_network(value: str) -> str:
    """Aceite somente endereços IP ou redes explícitas na configuração."""
    try:
        network = ip_network(value)
    except ValueError as error:
        raise ArgumentTypeError("Informe um IP ou uma rede CIDR.") from error
    return str(network)


def configure_credentials(
    data_directory: Path, username: str, *, create_admin: bool,
) -> None:
    """Leia a senha pelo terminal e configure a conta indicada."""
    with catch_warnings():
        simplefilter("error", GetPassWarning)
        password = getpass("Senha: ")
        confirmation = getpass("Repita a senha: ")
    if password != confirmation:
        raise ValueError("As senhas informadas são diferentes.")
    repository = SQLiteWebRepository(
        database_path(WebMode.REAL, data_directory),
    )
    repository.initialize()
    access = AccessService(repository)
    if create_admin:
        access.create_first_admin(username, password)
        print("Primeiro administrador cadastrado.")
    else:
        access.link_buyer(username, password)
        print("Credenciais vinculadas à conta existente.")


if __name__ == "__main__":
    main()
