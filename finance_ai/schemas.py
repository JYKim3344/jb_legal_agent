from __future__ import annotations

from typing import Optional
from pydantic import BaseModel

OOD_REFUSAL = "This assistant only supports financial regulatory compliance queries."
LOW_RETRIEVAL_REFUSAL = "관련 규정을 확정적으로 찾지 못했습니다. 전문가(변호사) 검토가 필요합니다."


class Facts(BaseModel):
    asset_type: str
    cash_flow: str
    license_state: str


class ClarifierOutput(BaseModel):
    intent_classified: str
    financial_intent_confidence: float
    facts: Facts
    is_complete: bool
    follow_up_question: Optional[str] = None
    rag_search_query: str = ""


class ResearcherChunk(BaseModel):
    chunk_id: str
    text: str
    source: str
    similarity: float
    updated_at: str


class ResearcherOutput(BaseModel):
    chunks: list[ResearcherChunk]
    max_similarity: float


class AttorneyOutput(BaseModel):
    issue: str
    rule: str
    analysis: str
    conclusion: str
    citations: list[str]


class FinalReport(BaseModel):
    markdown: str
    disclaimer_injected: bool
