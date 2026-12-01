from os import getenv

from agno.agent import Agent
from agno.models.groq import Groq
from dotenv import load_dotenv


def main() -> None:
    load_dotenv()
    if not getenv("GROQ_API_KEY"):
        raise SystemExit("Configure GROQ_API_KEY no arquivo .env.")

    model_id = "openai/gpt-oss-120b"
    revendedor = Agent(
        name="Revendedor",
        model=Groq(id=model_id),
        instructions="Você é um revendedor que busca reunir ingressos para revenda.",
    )
    defensor = Agent(
        name="Defensor",
        model=Groq(id=model_id),
        instructions="Você é o defensor da plataforma e busca distribuir os ingressos de forma justa.",
    )

    for agente in (revendedor, defensor):
        resposta = agente.run("Diga olá e apresente seu papel em uma frase, em português.")
        print(f"{agente.name}: {resposta.content}")


if __name__ == "__main__":
    main()
