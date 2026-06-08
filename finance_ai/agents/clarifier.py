from __future__ import annotations

import json
import re

from finance_ai.config import claude_runner
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import ClarifierOutput, Facts, OOD_REFUSAL

OOD_CONFIDENCE_THRESHOLD = 0.8


def run(query: str) -> ClarifierOutput | str:
    raw = claude_runner.ask(
        system=load_prompt("clarifier_system.txt"),
        user=query,
        model_type="clarifier",
    )

    data = _parse_json(raw)
    if data is None:
        return OOD_REFUSAL

    intent = data.get("intent_classified") or "unknown"
    
    val = data.get("financial_intent_confidence")
    try:
        confidence = float(val) if val is not None else 0.0
    except (ValueError, TypeError):
        confidence = 0.0

    raw_facts = data.get("facts")
    if not isinstance(raw_facts, dict):
        raw_facts = {"asset_type": "", "cash_flow": "", "license_state": ""}
    else:
        raw_facts = {
            "asset_type": raw_facts.get("asset_type") or "",
            "cash_flow": raw_facts.get("cash_flow") or "",
            "license_state": raw_facts.get("license_state") or "",
        }

    output = ClarifierOutput(
        intent_classified=intent,
        financial_intent_confidence=confidence,
        facts=Facts(**raw_facts),
        is_complete=bool(data.get("is_complete", False)),
        follow_up_question=data.get("follow_up_question"),
        rag_search_query=data.get("rag_search_query") or "",
    )

    if output.financial_intent_confidence < OOD_CONFIDENCE_THRESHOLD:
        return OOD_REFUSAL

    return output


def _parse_json(text: str) -> dict | None:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return None
