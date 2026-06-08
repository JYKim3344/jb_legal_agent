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
    chunks_list = []
    max_similarity = 0.0
    
    # 1) Search using structured facts (k=4)
    facts_text = f"{clarifier_output.facts.asset_type} {clarifier_output.facts.cash_flow} {clarifier_output.facts.license_state}".strip()
    if facts_text:
        c_facts, s_facts = _vector_search(facts_text, k=4)
        chunks_list.append(c_facts)
        max_similarity = max(max_similarity, s_facts)
        
    # 2) Search using AI-rewritten legal query (k=5) - bridges semantic gap!
    q_rewritten = clarifier_output.rag_search_query.strip()
    if q_rewritten:
        c_rewritten, s_rewritten = _vector_search(q_rewritten, k=5)
        chunks_list.append(c_rewritten)
        max_similarity = max(max_similarity, s_rewritten)
        
    # 3) Search using raw user query (k=4) - keyword match assistance
    if raw_query:
        c_raw, s_raw = _vector_search(raw_query, k=4)
        chunks_list.append(c_raw)
        max_similarity = max(max_similarity, s_raw)

    # Merge all retrieved vector chunks with deduplication
    vector_chunks = []
    for c_group in chunks_list:
        vector_chunks = merge_chunks(vector_chunks, c_group)

    # Source-level Hydration: Retrieve all sibling chunks for any hit law source to ensure full article context.
    # Also link twin sources (e.g. Credit Info Act <-> PIPA) so they hydrate together for complete analysis.
    TWIN_SOURCES = {
        "Credit_Information_Act_Art_32": ["Personal_Information_Protection_Act_Art_15", "Personal_Information_Protection_Act_Art_16"],
        "Credit_Information_Act_Art_34": ["Personal_Information_Protection_Act_Art_15", "Personal_Information_Protection_Act_Art_16"],
        "신용정보의_이용_및_보호에_관한_법률_Art_32": ["Personal_Information_Protection_Act_Art_15", "Personal_Information_Protection_Act_Art_16"],
        "신용정보의_이용_및_보호에_관한_법률_Art_34": ["Personal_Information_Protection_Act_Art_15", "Personal_Information_Protection_Act_Art_16"],
        "Personal_Information_Protection_Act_Art_15": [
            "Credit_Information_Act_Art_32",
            "Credit_Information_Act_Art_34",
            "신용정보의_이용_및_보호에_관한_법률_Art_32",
            "신용정보의_이용_및_보호에_관한_법률_Art_34"
        ],
        "Personal_Information_Protection_Act_Art_16": [
            "Credit_Information_Act_Art_32",
            "Credit_Information_Act_Art_34",
            "신용정보의_이용_및_보호에_관한_법률_Art_32",
            "신용정보의_이용_및_보호에_관한_법률_Art_34"
        ],
    }

    hydrated_chunks = []
    seen_sources = set()
    collection = get_collection()

    sources_to_hydrate = []
    for chunk in vector_chunks:
        if not chunk.source or chunk.source.startswith("static_missing_"):
            hydrated_chunks.append(chunk)
            continue
        sources_to_hydrate.append(chunk.source)
        if chunk.source in TWIN_SOURCES:
            sources_to_hydrate.extend(TWIN_SOURCES[chunk.source])

    for src in sources_to_hydrate:
        if src not in seen_sources:
            seen_sources.add(src)
            res_all = collection.get(where={"source": src})
            if res_all and res_all.get("documents"):
                for idx, doc in enumerate(res_all["documents"]):
                    hydrated_chunks.append(
                        ResearcherChunk(
                            chunk_id=res_all["ids"][idx],
                            text=doc,
                            source=src,
                            similarity=1.0,
                            updated_at=res_all["metadatas"][idx].get("updated_at", "static")
                        )
                    )
        else:
            pass

    static_chunks = _get_static_chunks(clarifier_output.intent_classified)

    if not static_chunks and max_similarity < RETRIEVAL_THRESHOLD:
        return LOW_RETRIEVAL_REFUSAL

    merged = merge_chunks(static_chunks, hydrated_chunks)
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
