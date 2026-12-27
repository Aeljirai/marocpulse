import os

from dotenv import load_dotenv
from google import genai
from google.cloud import bigquery
from google.genai import types
from pinecone import Pinecone, ServerlessSpec

MODEL = "gemini-embedding-2"
DIMENSION = 768
INDEX_NAME = "marocpulse-news"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 100


def fetch_articles(client: bigquery.Client) -> list[dict]:
    query = """
        SELECT article_id, source, title, summary, url, published_date
        FROM marts.dim_articles
    """
    return [dict(row) for row in client.query(query).result()]


def chunk_text(text: str) -> list[str]:
    step = CHUNK_SIZE - CHUNK_OVERLAP
    last_start = max(len(text) - CHUNK_OVERLAP, 1)
    return [text[i : i + CHUNK_SIZE] for i in range(0, last_start, step)]


def build_chunks(articles: list[dict]) -> list[dict]:
    chunks = []
    for article in articles:
        for i, text in enumerate(chunk_text(article["summary"] or article["title"])):
            chunks.append(
                {
                    "id": f"{article['article_id']}-{i}",
                    "title": article["title"],
                    "url": article["url"],
                    "source": article["source"],
                    "date": article["published_date"].isoformat(),
                    "text": text,
                }
            )
    return chunks


def keep_new(chunks: list[dict], index) -> list[dict]:
    existing = set()
    ids = [chunk["id"] for chunk in chunks]
    for i in range(0, len(ids), 100):
        existing.update(index.fetch(ids=ids[i : i + 100]).vectors)
    return [chunk for chunk in chunks if chunk["id"] not in existing]


def embed(text: str, client: genai.Client) -> list[float]:
    response = client.models.embed_content(
        model=MODEL,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=DIMENSION),
    )
    return response.embeddings[0].values


def get_index(pc: Pinecone):
    if not pc.has_index(INDEX_NAME):
        pc.create_index(
            name=INDEX_NAME,
            dimension=DIMENSION,
            metric="cosine",
            spec=ServerlessSpec(cloud="aws", region="us-east-1"),
        )
    return pc.Index(INDEX_NAME)


def main() -> None:
    load_dotenv()
    project = os.environ["GCP_PROJECT"]
    bq = bigquery.Client(project=project, location=os.environ["GCP_REGION"])
    gemini = genai.Client(vertexai=True, project=project, location="global")
    index = get_index(Pinecone(api_key=os.environ["PINECONE_API_KEY"]))

    chunks = build_chunks(fetch_articles(bq))
    new_chunks = keep_new(chunks, index)
    print(f"{len(chunks)} chunks, {len(new_chunks)} new")

    for chunk in new_chunks:
        metadata = {key: value for key, value in chunk.items() if key != "id"}
        document = f"title: {chunk['title']} | text: {chunk['text']}"
        index.upsert(
            vectors=[
                {
                    "id": chunk["id"],
                    "values": embed(document, gemini),
                    "metadata": metadata,
                }
            ]
        )
        print("Indexed", chunk["title"])


if __name__ == "__main__":
    main()
