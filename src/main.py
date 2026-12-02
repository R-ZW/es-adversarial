"""Ponto de entrada da demonstração dos agentes."""

from os import getenv

from agno.agent import Agent
from agno.models.groq import Groq
from dotenv import load_dotenv


def main() -> None:
    """Execute os dois agentes e exiba suas apresentações."""
    load_dotenv()
    if not getenv("GROQ_API_KEY"):
        raise SystemExit("Configure GROQ_API_KEY no arquivo .env.")

    model_id = "openai/gpt-oss-120b"
    reseller = Agent(
        name="Revendedor",
        model=Groq(id=model_id),
        instructions=(
            "Você é um revendedor que busca reunir ingressos para revenda."
        ),
    )
    defender = Agent(
        name="Defensor",
        model=Groq(id=model_id),
        instructions=(
            "Você é o defensor da plataforma e busca distribuir os ingressos "
            "de forma justa."
        ),
    )

    greeting_prompt = (
        "Diga olá e apresente seu papel em uma frase, em português."
    )
    for agent in (reseller, defender):
        response = agent.run(greeting_prompt)
        print(f"{agent.name}: {response.content}")


if __name__ == "__main__":
    main()
