from __future__ import annotations

import json
import os

from finance_ai.rag.embed import embed
from finance_ai.rag.mapping import MAPPING_RULES
from finance_ai.rag.store import get_collection
from finance_ai.schemas import (
    ClarifierOutput,
    LOW_RETRIEVAL_REFUSAL,
    ResearcherChunk,
    ResearcherOutput,
)

RETRIEVAL_THRESHOLD = float(os.environ.get("RETRIEVAL_THRESHOLD", "0.35"))
TOP_K = 5


def run(clarifier_output: ClarifierOutput) -> ResearcherOutput | str:
    query_text = json.dumps(clarifier_output.facts.model_dump())

    vector_chunks, max_similarity = _vector_search(query_text)
    static_chunks = _get_static_chunks(clarifier_output.intent_classified)

    if not static_chunks and max_similarity < RETRIEVAL_THRESHOLD:
        return LOW_RETRIEVAL_REFUSAL

    merged = merge_chunks(static_chunks, vector_chunks)
    return ResearcherOutput(chunks=merged, max_similarity=max_similarity)


def _vector_search(query_text: str) -> tuple[list[ResearcherChunk], float]:
    collection = get_collection()
    query_vec = embed([query_text])[0]
    results = collection.query(
        query_embeddings=[query_vec],
        n_results=TOP_K,
        include=["documents", "metadatas", "distances"],
    )

    chunks: list[ResearcherChunk] = []
    max_similarity = 0.0

    for i, chunk_id in enumerate(results["ids"][0]):
        similarity = 1.0 - results["distances"][0][i]
        max_similarity = max(max_similarity, similarity)
        chunks.append(
            ResearcherChunk(
                chunk_id=chunk_id,
                text=results["documents"][0][i],
                source=results["metadatas"][0][i].get("source", ""),
                similarity=similarity,
                updated_at=results["metadatas"][0][i].get("updated_at", ""),
            )
        )

    return chunks, max_similarity


def _get_static_chunks(intent: str) -> list[ResearcherChunk]:
    key = intent.lower().replace(" ", "_")
    sources = MAPPING_RULES.get(key, [])
    return [
        ResearcherChunk(
            chunk_id=f"static_{src}",
            text=f"[Static mapping — load actual content from: {src}]",
            source=src,
            similarity=1.0,
            updated_at="static",
        )
        for src in sources
    ]


def merge_chunks(
    static: list[ResearcherChunk],
    vector: list[ResearcherChunk],
) -> list[ResearcherChunk]:
    """Static chunks first; dedup by chunk_id; static wins on conflict."""
    seen: set[str] = set()
    merged: list[ResearcherChunk] = []
    for chunk in static + vector:
        if chunk.chunk_id not in seen:
            seen.add(chunk.chunk_id)
            merged.append(chunk)
    return merged
