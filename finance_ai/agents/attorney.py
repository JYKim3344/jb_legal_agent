from __future__ import annotations

import re

from finance_ai.config.client import get_client
from finance_ai.config.models import MODEL_ATTORNEY
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import AttorneyOutput, ClarifierOutput, ResearcherOutput

_CITATION_RE = re.compile(r"\[[\w\s/|_\-\.]+\]")


def run(clarifier_output: ClarifierOutput, researcher_output: ResearcherOutput) -> AttorneyOutput:
    context = "\n\n".join(
        f"[{c.chunk_id}] ({c.source})\n{c.text}" for c in researcher_output.chunks
    )
    user_content = (
        f"## Retrieved Regulatory Context\n{context}\n\n"
        f"## Business Facts\n{clarifier_output.model_dump_json(indent=2)}"
    )

    response = get_client().messages.create(
        model=MODEL_ATTORNEY,
        max_tokens=4096,
        system=load_prompt("attorney_system.txt"),
        messages=[{"role": "user", "content": user_content}],
    )

    raw = response.content[0].text
    return AttorneyOutput(
        issue=_extract_tag(raw, "issue"),
        rule=_extract_tag(raw, "rule"),
        analysis=_extract_tag(raw, "analysis"),
        conclusion=_extract_tag(raw, "conclusion"),
        citations=_extract_citations(raw),
    )


def _extract_tag(text: str, tag: str) -> str:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # fallback: find lines after the tag keyword
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if tag.upper() in line.upper() and i + 1 < len(lines):
            return "\n".join(lines[i + 1 : i + 4]).strip()
    return ""


def _extract_citations(text: str) -> list[str]:
    return _CITATION_RE.findall(text)
