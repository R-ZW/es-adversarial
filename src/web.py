"""Inicie a interface web local da bilheteria."""

from argparse import ArgumentParser
from pathlib import Path

import uvicorn

from scalper_obliterator_3000.presentation.web.app import WebMode, create_app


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
        "--port", type=int, default=8000,
        help="Porta local do servidor (padrão: 8000).",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "tmp",
        help="Diretório dos bancos SQLite (padrão: tmp do repositório).",
    )
    options = parser.parse_args()
    app = create_app(options.mode, options.data_dir)
    uvicorn.run(app, host="127.0.0.1", port=options.port)


if __name__ == "__main__":
    main()
