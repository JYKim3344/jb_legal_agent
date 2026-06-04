from unittest.mock import MagicMock, patch

import pytest

from finance_ai.schemas import (
    AttorneyOutput,
    ClarifierOutput,
    Facts,
    LOW_RETRIEVAL_REFUSAL,
    OOD_REFUSAL,
    ResearcherChunk,
)


# ── Agent 1: OOD gate ─────────────────────────────────────────────────────────

def _make_clarifier_response(text: str) -> MagicMock:
    msg = MagicMock()
    msg.content = [MagicMock(text=text)]
    return msg


def test_ood_gate_fires_on_low_confidence():
    payload = '{"intent_classified":"divorce","financial_intent_confidence":0.2,"facts":{"asset_type":"","cash_flow":"","license_state":""},"is_complete":true,"follow_up_question":null}'
    with patch("finance_ai.agents.clarifier.get_client") as mock_get:
        mock_get.return_value.messages.create.return_value = _make_clarifier_response(payload)
        from finance_ai.agents import clarifier
        result = clarifier.run("이혼 소송에서 재산 분할은 어떻게 하나요?")
    assert result == OOD_REFUSAL


def test_ood_gate_passes_on_high_confidence():
    payload = '{"intent_classified":"STO_Platform_Launch","financial_intent_confidence":0.94,"facts":{"asset_type":"Real_Estate_Fractional_Ownership","cash_flow":"Third_party_trust","license_state":"None"},"is_complete":true,"follow_up_question":null}'
    with patch("finance_ai.agents.clarifier.get_client") as mock_get:
        mock_get.return_value.messages.create.return_value = _make_clarifier_response(payload)
        from finance_ai.agents import clarifier
        result = clarifier.run("부동산 조각 투자 플랫폼 런칭 시 필요한 금융 규제는?")
    assert isinstance(result, ClarifierOutput)
    assert result.financial_intent_confidence >= 0.8


# ── Agent 2: Retrieval gate ───────────────────────────────────────────────────

def _make_clarifier_output() -> ClarifierOutput:
    return ClarifierOutput(
        intent_classified="unknown",
        financial_intent_confidence=0.9,
        facts=Facts(asset_type="unknown", cash_flow="unknown", license_state="unknown"),
        is_complete=True,
    )


def test_retrieval_gate_fires_on_low_similarity():
    mock_col = MagicMock()
    mock_col.query.return_value = {
        "ids": [["chunk1"]],
        "documents": [["irrelevant text"]],
        "metadatas": [[{"source": "x", "updated_at": "2024-01-01"}]],
        "distances": [[0.9]],  # similarity = 0.1 < threshold
    }
    with patch("finance_ai.agents.researcher.get_collection", return_value=mock_col), \
         patch("finance_ai.agents.researcher.embed", return_value=[[0.0] * 768]), \
         patch("finance_ai.agents.researcher._get_static_chunks", return_value=[]):
        from finance_ai.agents import researcher
        result = researcher.run(_make_clarifier_output())
    assert result == LOW_RETRIEVAL_REFUSAL


def test_retrieval_gate_passes_on_high_similarity():
    mock_col = MagicMock()
    mock_col.query.return_value = {
        "ids": [["chunk1"]],
        "documents": [["자본시장법 제4조 관련 내용"]],
        "metadatas": [[{"source": "Capital_Markets_Act", "updated_at": "2024-01-01"}]],
        "distances": [[0.2]],  # similarity = 0.8 > threshold
    }
    with patch("finance_ai.agents.researcher.get_collection", return_value=mock_col), \
         patch("finance_ai.agents.researcher.embed", return_value=[[0.0] * 768]), \
         patch("finance_ai.agents.researcher._get_static_chunks", return_value=[]):
        from finance_ai.agents import researcher
        result = researcher.run(_make_clarifier_output())
    from finance_ai.schemas import ResearcherOutput
    assert isinstance(result, ResearcherOutput)


# ── Agent 2: Merge policy ─────────────────────────────────────────────────────

def test_merge_policy_static_wins_on_conflict():
    static = ResearcherChunk(chunk_id="dup", text="static text", source="static", similarity=1.0, updated_at="static")
    vector = ResearcherChunk(chunk_id="dup", text="vector text", source="vector", similarity=0.9, updated_at="2024-01-01")

    from finance_ai.agents.researcher import merge_chunks
    merged = merge_chunks([static], [vector])

    assert len(merged) == 1
    assert merged[0].source == "static"


def test_merge_policy_no_duplicates():
    chunk_a = ResearcherChunk(chunk_id="a", text="a", source="s", similarity=1.0, updated_at="static")
    chunk_b = ResearcherChunk(chunk_id="b", text="b", source="v", similarity=0.8, updated_at="2024-01-01")

    from finance_ai.agents.researcher import merge_chunks
    merged = merge_chunks([chunk_a], [chunk_b])

    assert len(merged) == 2


# ── Agent 3: Citation extraction ──────────────────────────────────────────────

def test_citations_extracted_correctly():
    raw = (
        "<rule>자본시장법 제4조 [Capital_Markets_Act_Art_4]</rule>"
        "<analysis>분석 내용 [FSC_STO_2024]</analysis>"
    )
    from finance_ai.agents.attorney import _extract_citations
    citations = _extract_citations(raw)
    assert "[Capital_Markets_Act_Art_4]" in citations
    assert "[FSC_STO_2024]" in citations


def test_fallback_parser_on_broken_xml():
    broken = "<issue>핵심 쟁점<rule>일부 규정 [chunk_1]</rule>"
    from finance_ai.agents.attorney import _extract_tag
    rule = _extract_tag(broken, "rule")
    assert "일부 규정" in rule or rule == ""


# ── Agent 4: Disclaimer injection ────────────────────────────────────────────

def test_disclaimer_always_injected():
    attorney_out = AttorneyOutput(
        issue="Test",
        rule="Test rule [chunk_1]",
        analysis="Test analysis [chunk_1]",
        conclusion="Test conclusion",
        citations=["[chunk_1]"],
    )
    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="## Compliance Report\n\nSome content.")]

    with patch("finance_ai.agents.editor.get_client") as mock_get:
        mock_get.return_value.messages.create.return_value = mock_response
        from finance_ai.agents import editor
        result = editor.run(attorney_out)

    assert result.disclaimer_injected is True
    assert "면책 고지" in result.markdown
