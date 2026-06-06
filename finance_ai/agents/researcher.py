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
TOP_K = 3



def run(clarifier_output: ClarifierOutput, raw_query: str = "") -> ResearcherOutput | str:
    facts_text = json.dumps(clarifier_output.facts.model_dump(), ensure_ascii=False)
    
    # 1. Search using structured facts
    vector_chunks_facts, max_sim_facts = _vector_search(facts_text, k=8)
    
    # 2. Search using raw query (if provided) to capture specific keywords/facets
    if raw_query:
        vector_chunks_raw, max_sim_raw = _vector_search(raw_query, k=8)
        vector_chunks = merge_chunks(vector_chunks_facts, vector_chunks_raw)
        max_similarity = max(max_sim_facts, max_sim_raw)
    else:
        vector_chunks = vector_chunks_facts
        max_similarity = max_sim_facts

    static_chunks = _get_static_chunks(clarifier_output.intent_classified)

    if not static_chunks and max_similarity < RETRIEVAL_THRESHOLD:
        return LOW_RETRIEVAL_REFUSAL

    merged = merge_chunks(static_chunks, vector_chunks)
    return ResearcherOutput(chunks=merged, max_similarity=max_similarity)


def _vector_search(query_text: str, k: int = TOP_K) -> tuple[list[ResearcherChunk], float]:
    collection = get_collection()
    query_vec = embed([query_text])[0]
    results = collection.query(
        query_embeddings=[query_vec],
        n_results=k,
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


_INTENT_KEYWORDS: dict[str, list[str]] = {
    "sto_platform_launch": ["sto", "security token", "토큰증권"],
    "token_security":      ["token_security", "토큰 증권", "디지털증권"],
    "fractional_investment":["fractional", "조각투자", "분산투자"],
    "p2p_lending":         ["p2p", "온라인투자연계", "peer"],
    "crypto_exchange":     ["crypto", "virtual asset", "가상자산", "vasp", "거래소"],
    "private_equity":      ["private equity", "사모", "pe fund"],
}


def _resolve_mapping_key(intent: str) -> str | None:
    normalized = intent.lower()
    # exact match first
    exact = normalized.replace(" ", "_")
    if exact in MAPPING_RULES:
        return exact
    # keyword fallback
    for key, keywords in _INTENT_KEYWORDS.items():
        if any(kw in normalized for kw in keywords):
            return key
    return None


def _get_static_chunks(intent: str) -> list[ResearcherChunk]:
    key = _resolve_mapping_key(intent)
    sources = MAPPING_RULES.get(key, []) if key else []
    collection = get_collection()
    
    chunks: list[ResearcherChunk] = []
    for src in sources:
        result = collection.get(
            where={"source": src}
        )
        if result and result.get("documents") and len(result["documents"]) > 0:
            for i, doc in enumerate(result["documents"]):
                chunk_id = result["ids"][i]
                metadata = result["metadatas"][i] if result.get("metadatas") else {}
                chunks.append(
                    ResearcherChunk(
                        chunk_id=chunk_id,
                        text=doc,
                        source=src,
                        similarity=1.0,
                        updated_at=metadata.get("updated_at", "static"),
                    )
                )
        else:
            # Fallback if not found in ChromaDB yet
            chunks.append(
                ResearcherChunk(
                    chunk_id=f"static_missing_{src}",
                    text=f"[Static Mapping Warning: Source '{src}' content not found in database]",
                    source=src,
                    similarity=1.0,
                    updated_at="missing",
                )
            )
    return chunks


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
