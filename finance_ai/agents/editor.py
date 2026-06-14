from __future__ import annotations

from finance_ai.config import claude_runner
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import AttorneyOutput, FinalReport

DISCLAIMER = """> **⚠️ 면책 고지**: 본 답변은 일반적인 규제 정보 제공을 목적으로 하며 법적 자문(legal advice)이
> 아닙니다. 실제 사업 추진 전 반드시 자격을 갖춘 변호사 및 금융 당국(FSC)의 공식 검토를
> 받으시기 바랍니다. 본 시스템의 출력에 근거한 의사결정의 책임은 이용자에게 있습니다.
> (참조 법령은 작성 시점 기준이며 개정되었을 수 있습니다.)"""


import re

def run(attorney_output: AttorneyOutput) -> FinalReport:
    # Use a robust bracket-matching pattern to support parenthesis and diverse characters
    citation_pattern = re.compile(r"\[[^\]]+\]")
    
    def filter_uncited_sentences(text: str) -> str:
        # Pre-clean HTML line breaks and split by paragraphs (double newline)
        text_clean = re.sub(r"<br\s*/?>", "\n", text)
        paragraphs = text_clean.split("\n\n")
        filtered_paragraphs = []
        
        for para in paragraphs:
            para_strip = para.strip()
            if not para_strip:
                filtered_paragraphs.append("")
                continue
            
            # Check if this paragraph contains a valid citation
            has_citation = bool(citation_pattern.search(para_strip))
            
            if has_citation:
                # If paragraph has a citation, we keep the entire paragraph (including any newlines)
                filtered_paragraphs.append(para)
            else:
                # If no citation exists in the entire paragraph, check line by line
                lines = para.split("\n")
                filtered_lines = []
                for line in lines:
                    line_strip = line.strip()
                    if not line_strip:
                        filtered_lines.append("")
                        continue
                    
                    # Split into sentences
                    sentences = re.split(r"(?<!\b\d)(?<=\.)\s+", line)
                    filtered_sentences = []
                    for sent in sentences:
                        sent_strip = sent.strip()
                        if not sent_strip:
                            continue
                        
                        has_sent_citation = bool(citation_pattern.search(sent_strip))
                        contains_law_keyword = any(
                            kw in sent_strip.lower() 
                            for kw in ["법", "시행령", "조", "항", "고시", "가이드라인", "act", "decree", "article", "section", "guideline"]
                        )
                        if contains_law_keyword and not has_sent_citation:
                            # Keep short bullet points or list headers
                            if len(sent_strip) < 15 or sent_strip.startswith(("-", "*", "1.", "2.", "3.", "4.", "5.", "6.", "7.", "8.", "9.")):
                                filtered_sentences.append(sent)
                            else:
                                continue
                        else:
                            filtered_sentences.append(sent)
                    
                    if filtered_sentences:
                        filtered_lines.append(" ".join(filtered_sentences))
                
                # Reconstruct paragraph if there are remaining valid lines
                valid_lines = [l for l in filtered_lines if l.strip()]
                if valid_lines:
                    filtered_paragraphs.append("\n".join(filtered_lines))
        
        return "\n\n".join(filtered_paragraphs)

    filtered_rule = filter_uncited_sentences(attorney_output.rule)
    filtered_analysis = filter_uncited_sentences(attorney_output.analysis)


    report_body = (
        f"# 📋 금융 규제 컴플라이언스 검토 보고서\n\n"
        f"---\n\n"
        f"### 🔍 1. 핵심 규제 쟁점 (Issue)\n{attorney_output.issue if attorney_output.issue.strip() else '본 건과 매칭되는 핵심 규제 쟁점을 식별하지 못했습니다.'}\n\n"
        f"---\n\n"
        f"### 📖 2. 관련 법령 및 규정 근거 (Rule)\n{filtered_rule if filtered_rule.strip() else '본 건 분석에 적합한 RAG 법령 근거를 찾지 못했거나 필터링되었습니다.'}\n\n"
        f"---\n\n"
        f"### ✍️ 3. 비즈니스 사례별 상세 분석 (Analysis)\n{filtered_analysis if filtered_analysis.strip() else '상세 분석을 수행할 비즈니스 팩트가 충분하지 않습니다.'}\n\n"
        f"---\n\n"
        f"### 💡 4. 대응 방안 및 최종 종합 의견 (Conclusion)\n{attorney_output.conclusion if attorney_output.conclusion.strip() else '대응 방안 및 권고 사항이 생성되지 않았습니다.'}"
    )

    report = f"{DISCLAIMER}\n\n---\n\n{report_body}"

    # ── Post-processing: Convert RAG ID & English names to clean Korean law citations ──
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
        "p2p법": "온투법",
        "특금법": "특금법",
        "자본시장법": "자본시장법",
        "가상자산이용자보호법": "가상자산이용자보호법",
        "개인정보보호법": "개인정보보호법",
        "금융소비자보호법": "금융소비자보호법",
        "신용정보법": "신용정보법",
        "유사수신행위법": "유사수신행위법",
        "여전법": "여전법",
        "대부업법": "대부업법",
        "은행법": "은행법",
        "fsc_sto_guidelines_2024": "금융위 토큰증권 가이드라인",
        "fsc_sto_guidelines_2024.txt": "금융위 토큰증권 가이드라인",
        "fsc_fractional_investment_guidelines_2023": "금융위 조각투자 가이드라인",
        "fsc_fractional_investment_guidelines_2023.txt": "금융위 조각투자 가이드라인",
        "fpe_consultation_manual.txt": "사모펀드 업무 매뉴얼",
        "fsc_p2p_guidelines_2023.txt": "금융위 온라인투자연계금융 가이드라인",
        "fsc_vasp_registration_guidelines.txt": "금융위 가상자산사업자 신고 가이드라인",
    }

    def convert_citation_to_korean(match: re.Match) -> str:
        content = match.group(0)[1:-1].strip()
        
        # 1. If it's a raw RAG ID, strip it entirely
        if re.match(r'^[0-9a-fA-F]{12,64}$', content) or content.startswith("static_"):
            return ""
            
        # 2. Extract law name
        if "|" in content:
            _, raw_law = content.split("|", 1)
            raw_law = raw_law.strip()
        else:
            raw_law = content
            
        # If raw_law itself looks like a RAG ID or is empty, return empty
        if re.match(r'^[0-9a-fA-F]{12,64}$', raw_law) or raw_law.startswith("static_") or not raw_law:
            return ""
            
        # If it's already clean Korean law format (e.g. 자본시장법 제4조)
        if any(kor in raw_law for kor in ["법", "시행령", "가이드라인"]):
            return f"[{raw_law}]"
            
        parts = raw_law.split("_")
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
        korean_law_name = LAW_NAME_MAP.get(law_key, law_key.upper())
        return f"[{korean_law_name}{article_str}]"

    report = re.sub(r"\[[^\]]+\]", convert_citation_to_korean, report)
    # Clean up double spaces that might occur from stripping RAG IDs
    report = re.sub(r" {2,}", " ", report)

    # Clean up internal technical terms and raw filenames
    replacements = {
        "FSC_Fractional_Investment_Guidelines_2023.txt": "금융위원회 조각투자 가이드라인",
        "FSC_STO_Guidelines_2024.txt": "금융위원회 토큰증권 가이드라인",
        "FPE_Consultation_Manual.txt": "사모펀드 업무 매뉴얼",
        "FSC_P2P_Guidelines_2023.txt": "금융위원회 온라인투자연계금융 가이드라인",
        "FSC_VASP_Registration_Guidelines.txt": "금융위원회 가상자산사업자 신고 가이드라인",
        "FSC_STO_Guidelines_2024": "금융위원회 토큰증권 가이드라인",
        "FSC_Fractional_Investment_Guidelines_2023": "금융위원회 조각투자 가이드라인",
        "FSC_STO_GUIDELINES_2024.TXT": "금융위원회 토큰증권 가이드라인",
        "FSC_STO_GUIDELINES_2024": "금융위원회 토큰증권 가이드라인",
        "FSC_FRACTIONAL_INVESTMENT_GUIDELINES_2023.TXT": "금융위원회 조각투자 가이드라인",
        "FSC_FRACTIONAL_INVESTMENT_GUIDELINES_2023": "금융위원회 조각투자 가이드라인",
        "FSC_P2P_GUIDELINES_2023.TXT": "금융위원회 온라인투자연계금융 가이드라인",
        "FSC_P2P_GUIDELINES_2023": "금융위원회 온라인투자연계금융 가이드라인",
        "FSC_VASP_REGISTRATION_GUIDELINES.TXT": "금융위원회 가상자산사업자 신고 가이드라인",
        "FSC_VASP_REGISTRATION_GUIDELINES": "금융위원회 가상자산사업자 신고 가이드라인",
        "RAG 제공 정보의 한계": "제공 자료의 한계",
        "RAG 컨텍스트": "검토 자료",
        "RAG 문서": "검토 법령 및 규정 자료",
        "RAG 내": "검토 자료 내",
        "RAG 데이터베이스": "검토 법령 자료",
    }
    for old, new in replacements.items():
        report = report.replace(old, new)

    return FinalReport(markdown=report, disclaimer_injected=True)

