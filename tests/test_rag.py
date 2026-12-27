from datetime import date
from types import SimpleNamespace

from rag.indexing import CHUNK_OVERLAP, CHUNK_SIZE, build_chunks, chunk_text, keep_new

ARTICLE = {
    "article_id": "abc",
    "title": "Titre",
    "summary": "Un resume court.",
    "url": "https://example.com/abc",
    "source": "medias24",
    "published_date": date(2026, 12, 27),
}


def test_short_text_gives_one_chunk():
    assert chunk_text("court") == ["court"]


def test_long_text_is_split_with_overlap_and_nothing_is_lost():
    text = "".join(chr(97 + i % 26) for i in range(2500))
    chunks = chunk_text(text)

    assert all(len(chunk) <= CHUNK_SIZE for chunk in chunks)
    assert chunks[0] + "".join(chunk[CHUNK_OVERLAP:] for chunk in chunks[1:]) == text


def test_chunk_keeps_the_metadata_needed_to_cite_the_article():
    chunk = build_chunks([ARTICLE])[0]

    assert chunk["id"] == "abc-0"
    assert chunk["title"] == "Titre"
    assert chunk["url"] == "https://example.com/abc"
    assert chunk["source"] == "medias24"
    assert chunk["date"] == "2026-12-27"


def test_only_new_chunks_are_kept():
    chunks = build_chunks([ARTICLE, {**ARTICLE, "article_id": "new"}])
    index = SimpleNamespace(fetch=lambda ids: SimpleNamespace(vectors={"abc-0": object()}))

    assert [chunk["id"] for chunk in keep_new(chunks, index)] == ["new-0"]
