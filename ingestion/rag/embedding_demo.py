import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

MODEL = "gemini-embedding-2"

load_dotenv()
client = genai.Client(vertexai=True, project=os.environ["GCP_PROJECT"], location="global")


def embed(text: str) -> list[float]:
    response = client.models.embed_content(
        model=MODEL,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=768),
    )
    return response.embeddings[0].values


def similarity(a: list[float], b: list[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


dirham = embed("Le dirham recule face à l'euro")
monnaie = embed("La monnaie marocaine perd de sa valeur")
pluie = embed("Fortes pluies attendues à Tanger")

print("Taille du vecteur :", len(dirham))
print("dirham / monnaie :", round(similarity(dirham, monnaie), 3))
print("dirham / pluie   :", round(similarity(dirham, pluie), 3))
