"""Configuração do modelo e registro local das decisões dos agentes."""

import json
from os import getenv
from pathlib import Path
from tempfile import TemporaryDirectory

from agno.models.groq import Groq
from dotenv import load_dotenv


def groq_model() -> Groq:
    """Carregue a credencial local e configure o modelo da bilheteria."""
    load_dotenv()
    if not getenv("GROQ_API_KEY"):
        raise RuntimeError("Configure GROQ_API_KEY no arquivo .env.")
    return Groq(id="openai/gpt-oss-120b", timeout=30, max_retries=1)


def save_decision_record(
    directory: Path, record_id: str, record: dict[str, object],
) -> None:
    """Publique o registro completo da proposta em um arquivo JSON."""
    directory.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".pending-", dir=directory) as temp:
        pending = Path(temp) / f"{record_id}.json"
        content = json.dumps(record, indent=2, ensure_ascii=False, default=str)
        pending.write_text(content + "\n", encoding="utf-8")
        pending.replace(directory / pending.name)
