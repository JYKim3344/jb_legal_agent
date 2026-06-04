from __future__ import annotations

import hashlib
from datetime import datetime, timezone

from finance_ai.rag.embed import embed
from finance_ai.rag.store import get_collection

CHUNK_SIZE = 512
CHUNK_OVERLAP = 64


def chunk_text(text: str, source: str) -> list[dict]:
    chunks = []
    start = 0
    while start < len(text):
        body = text[start : start + CHUNK_SIZE]
        chunk_id = hashlib.sha256(f"{source}:{start}:{body}".encode()).hexdigest()[:16]
        chunks.append(
            {
                "chunk_id": chunk_id,
                "text": body,
                "source": source,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        )
        start += CHUNK_SIZE - CHUNK_OVERLAP
    return chunks


def ingest(text: str, source: str) -> int:
    chunks = chunk_text(text, source)
    collection = get_collection()
    vectors = embed([c["text"] for c in chunks])
    collection.upsert(
        ids=[c["chunk_id"] for c in chunks],
        embeddings=vectors,
        documents=[c["text"] for c in chunks],
        metadatas=[{k: v for k, v in c.items() if k != "text"} for c in chunks],
    )
    return len(chunks)
