from __future__ import annotations

import re

from finance_ai.config import claude_runner
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import AttorneyOutput, ClarifierOutput, ResearcherOutput

_CITATION_RE = re.compile(r"\[[\w\s/|_\-\.]+\]")


def run(clarifier_output: ClarifierOutput, researcher_output: ResearcherOutput) -> AttorneyOutput:
    LAW_NAME_MAP = {
        "capital_markets_act": "자본시장법",
        "online_investment_linked_finance_act": "온투법",
        "specific_financial_information_act": "특금법",
        "virtual_asset_user_protection_act": "가상자산이용자보호법",
        "personal_information_protection_act": "개인정보보호법",
        "financial_consumer_protection_act": "금융소비자보호법",
        "credit_information_act": "신용정보법",
        "regulation_of_conducting_underwriting_business_without_permission_act": "유사수신행위법",
        "specialized_credit_finance_business_act": "여전법",
        "act_on_registration_of_credit_business_and_protection_of_finance_users": "대부업법",
        "banking_act": "은행법",
        "fsc_sto_guidelines_2024": "금융위 토큰증권 가이드라인",
        "fsc_sto_guidelines_2024.txt": "금융위 토큰증권 가이드라인",
        "fsc_fractional_investment_guidelines_2023": "금융위 조각투자 가이드라인",
        "fsc_fractional_investment_guidelines_2023.txt": "금융위 조각투자 가이드라인",
        "fpe_consultation_manual.txt": "사모펀드 업무 매뉴얼",
        "fsc_p2p_guidelines_2023.txt": "금융위 온라인투자연계금융 가이드라인",
        "fsc_vasp_registration_guidelines.txt": "금융위 가상자산사업자 신고 가이드라인",
    }
    
    def get_korean_source(raw_source: str) -> str:
        parts = raw_source.split("_")
        article_str = ""
        law_parts = []
        for i, part in enumerate(parts):
            if part.lower() in ("art", "article"):
                article_num_parts = parts[i+1:]
                if article_num_parts:
                    num_str = "-".join(article_num_parts)
                    if "-" in num_str:
                        main_num, sub_num = num_str.split("-", 1)
                        article_str = f" 제{main_num}조의{sub_num}"
                    else:
                        article_str = f" 제{num_str}조"
                break
            else:
                law_parts.append(part)
        law_key = "_".join(law_parts).lower()
        korean_law_name = LAW_NAME_MAP.get(law_key, raw_source)
        return f"{korean_law_name}{article_str}"

    context = "\n\n".join(
        f"[{c.chunk_id}] ({get_korean_source(c.source)})\n{c.text}" for c in researcher_output.chunks
    )
    user_content = (
        f"## Retrieved Regulatory Context\n{context}\n\n"
        f"## Business Facts\n{clarifier_output.model_dump_json(indent=2)}\n\n"
        f"REMINDER:\n"
        f"You MUST format your output with the XML tags: <issue>, <rule>, <analysis>, and <conclusion>.\n"
        f"Ensure every single tag is opened and closed correctly. Do NOT use placeholder texts inside the tags.\n"
        f"Keep the analysis and conclusion paragraphs in Korean and output them within the tags."
    )

    raw = claude_runner.ask(
        system=load_prompt("attorney_system.txt"),
        user=user_content,
        model_type="attorney",
    )

    issue = _extract_tag(raw, "issue")
    rule = _extract_tag(raw, "rule")
    analysis = _extract_tag(raw, "analysis")
    conclusion = _extract_tag(raw, "conclusion")

    # Fail-safe: if all tags failed to parse but LLM generated response, distribute raw text to prevent empty report
    if not (issue or rule or analysis or conclusion) and raw.strip():
        analysis = raw.strip()
        conclusion = "Please refer to the analysis section for details."

    return AttorneyOutput(
        issue=issue,
        rule=rule,
        analysis=analysis,
        conclusion=conclusion,
        citations=_extract_citations(raw),
    )


def _extract_tag(text: str, tag: str) -> str:
    placeholders = {
        "issue": "core regulatory challenge",
        "rule": "governing provisions",
        "analysis": "step-by-step comparison",
        "conclusion": "actionable mitigations"
    }

    # 1. Try pulling standard XML tag content first (non-placeholder match)
    matches = re.findall(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    for m in matches:
        m_clean = m.strip()
        if m_clean and placeholders[tag] not in m_clean.lower():
            # Remove any trailing HTML tags like <br> to clean output
            m_clean = re.sub(r"<br\s*/?>", "\n", m_clean)
            return m_clean.strip()

    # 2. Resilient fallback parsing if tags were empty or only had placeholders
    tag_upper = tag.upper()
    lines = text.split("\n")
    content_lines = []
    found_header = False

    for i, line in enumerate(lines):
        line_strip = line.strip()
        
        # Catch header markers or placeholder tags followed by actual content
        if f"<{tag}>" in line_strip and f"</{tag}>" in line_strip:
            if placeholders[tag] in line_strip.lower() and i + 1 < len(lines):
                next_line = lines[i+1].strip()
                if next_line and not (next_line.startswith("<") and next_line.endswith(">") and any(ph in next_line.lower() for ph in placeholders.values())):
                    found_header = True
                    content_lines = []
                    continue

        if (tag_upper in line_strip.upper() or placeholders[tag] in line_strip.lower()) and not found_header:
            found_header = True
            content_lines = []
            if ":" in line_strip:
                header_part = line_strip.split(":", 1)[1].strip()
                if header_part and placeholders[tag] not in header_part.lower():
                    content_lines.append(header_part)
            continue

        if found_header:
            # Stop if we hit another header section
            next_tags = [f"<{t}>" for t in placeholders.keys() if t != tag]
            next_headers = [t.upper() for t in placeholders.keys() if t != tag]
            next_placeholders = [placeholders[t] for t in placeholders.keys() if t != tag]
            
            is_next_section = (
                any(t in line_strip for t in next_tags) or
                any(h in line_strip.upper() for h in next_headers) or
                any(p in line_strip.lower() for p in next_placeholders)
            )
            if is_next_section:
                break
            content_lines.append(line)

    if found_header and content_lines:
        result_text = "\n".join(content_lines).strip()
        result_text = re.sub(r"<br\s*/?>", "\n", result_text)
        return result_text.strip()

    # 3. Simple line fallback
    for i, line in enumerate(lines):
        if tag_upper in line.upper() and i + 1 < len(lines):
            val = "\n".join(lines[i + 1 : i + 8]).strip()
            if val and placeholders[tag] not in val.lower():
                # Remove subsequent section headers to prevent leaking
                next_markers = [t.upper() for t in placeholders.keys() if t != tag]
                cleaned_val_lines = []
                for v_line in val.split("\n"):
                    if any(m in v_line.upper() for m in next_markers) or any(f"<{t}>" in v_line for t in placeholders.keys() if t != tag):
                        break
                    cleaned_val_lines.append(v_line)
                val = "\n".join(cleaned_val_lines).strip()
                val = re.sub(r"<br\s*/?>", "\n", val)
                return val.strip()
                
    return ""


def _extract_citations(text: str) -> list[str]:
    return _CITATION_RE.findall(text)

