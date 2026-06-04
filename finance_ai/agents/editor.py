from __future__ import annotations

from finance_ai.config.client import get_client
from finance_ai.config.models import MODEL_EDITOR
from finance_ai.prompts import load as load_prompt
from finance_ai.schemas import AttorneyOutput, FinalReport

DISCLAIMER = """> **⚠️ 면책 고지**: 본 답변은 일반적인 규제 정보 제공을 목적으로 하며 법적 자문(legal advice)이
> 아닙니다. 실제 사업 추진 전 반드시 자격을 갖춘 변호사 및 금융 당국(FSC)의 공식 검토를
> 받으시기 바랍니다. 본 시스템의 출력에 근거한 의사결정의 책임은 이용자에게 있습니다.
> (참조 법령은 작성 시점 기준이며 개정되었을 수 있습니다.)"""


def run(attorney_output: AttorneyOutput) -> FinalReport:
    irac_text = (
        f"ISSUE: {attorney_output.issue}\n\n"
        f"RULE: {attorney_output.rule}\n\n"
        f"ANALYSIS: {attorney_output.analysis}\n\n"
        f"CONCLUSION: {attorney_output.conclusion}"
    )

    response = get_client().messages.create(
        model=MODEL_EDITOR,
        max_tokens=4096,
        system=load_prompt("editor_system.txt"),
        messages=[{"role": "user", "content": irac_text}],
    )

    report_body = response.content[0].text
    report = f"{DISCLAIMER}\n\n---\n\n{report_body}"

    return FinalReport(markdown=report, disclaimer_injected=True)
