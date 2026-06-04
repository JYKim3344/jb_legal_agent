from __future__ import annotations

import json
import re

from finance_ai.config.client import get_client
from finance_ai.config.models import MODEL_CLARIFIER
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import ClarifierOutput, Facts, OOD_REFUSAL

OOD_CONFIDENCE_THRESHOLD = 0.8


def run(query: str) -> ClarifierOutput | str:
    response = get_client().messages.create(
        model=MODEL_CLARIFIER,
        max_tokens=1024,
        system=load_prompt("clarifier_system.txt"),
        messages=[{"role": "user", "content": query}],
    )

    raw = response.content[0].text
    data = _parse_json(raw)
    if data is None:
        return OOD_REFUSAL

    output = ClarifierOutput(
        intent_classified=data.get("intent_classified", "unknown"),
        financial_intent_confidence=float(data.get("financial_intent_confidence", 0.0)),
        facts=Facts(**data.get("facts", {"asset_type": "", "cash_flow": "", "license_state": ""})),
        is_complete=data.get("is_complete", False),
        follow_up_question=data.get("follow_up_question"),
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
