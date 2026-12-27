import os
import sys

from dotenv import load_dotenv
from google import genai
from pinecone import Pinecone

from rag.indexing import INDEX_NAME, embed


def search_news(question: str, top_k: int = 5) -> list[dict]:
    """Search Moroccan economic news by meaning.

    Args:
        question: What to look for, in natural language.
        top_k: Number of articles to return.

    Returns:
        Articles with score, title, url, date, source and text, closest first.
        They may be irrelevant: check the text before using them.
    """

    load_dotenv()
    gemini = genai.Client(vertexai=True, project=os.environ["GCP_PROJECT"], location="global")
    index = Pinecone(api_key=os.environ["PINECONE_API_KEY"]).Index(INDEX_NAME)

    vector = embed(f"task: question answering | query: {question}", gemini)
    results = index.query(vector=vector, top_k=top_k, include_metadata=True)
    return [{"score": round(match.score, 3), **match.metadata} for match in results.matches]


if __name__ == "__main__":
    for article in search_news(sys.argv[1]):
        print(article["score"], article["date"], article["title"])
        print("   ", article["url"])
