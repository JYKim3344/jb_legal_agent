import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Check env vars
required = ["MODEL_CLARIFIER", "MODEL_ATTORNEY", "MODEL_EDITOR"]
missing = [k for k in required if not os.environ.get(k)]
if not os.environ.get("ANTHROPIC_AUTH_TOKEN") and not os.environ.get("ANTHROPIC_API_KEY"):
    missing.append("ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY")
if missing:
    print(f"[FAIL] Missing env vars: {missing}")
    sys.exit(1)

from finance_ai.orchestrator import graph

print("=" * 80)
print("E2E TEST 1: 정상적인 금융 규제 질의 (STO / 조각투자)")
print("=" * 80)

query_1 = "STO 플랫폼을 출시해서 실물 부동산 조각투자를 공모 형식으로 발행하려고 합니다. 자본시장법상 증권 규제와 Sandbox 신청이 필요할까요?"
print(f"질문: {query_1}\n")

try:
    res_1 = graph.run(query_1)
    print(f"결과 상태: {res_1.get('status')}")
    if res_1.get("status") == "ok":
        print("\n[최종 생성 보고서 마크다운]")
        print("-" * 60)
        print(res_1.get("report"))
        print("-" * 60)
        print(f"디스클레이머 주입 여부: {res_1.get('disclaimer_injected')}")
    else:
        print(f"조기 종료 메시지: {res_1.get('message')}")
except Exception as e:
    import traceback
    print("오류 발생:")
    traceback.print_exc()

print("\n" + "=" * 80)
print("E2E TEST 2: 비금융 금융 외 질의 (Out-Of-Distribution)")
print("=" * 80)

query_2 = "오늘 서울 날씨는 어떻고 맛집 추천해 줘."
print(f"질문: {query_2}\n")

try:
    res_2 = graph.run(query_2)
    print(f"결과 상태: {res_2.get('status')}")
    if res_2.get("status") == "short_circuit":
        print(f"정상 조기 종료 메시지: {res_2.get('message')}")
    else:
        print(f"경고: E2E TEST 2가 조기 종료되지 않고 결과를 반환했습니다: {res_2.get('report')}")
except Exception as e:
    import traceback
    print("오류 발생:")
    traceback.print_exc()

print("\n" + "=" * 80)
print("E2E TEST 3: 정상적인 금융 규제 질의 (가상자산거래소)")
print("=" * 80)

query_3 = "가상자산 거래소를 설립하여 회원들 간에 거래를 중개하고 예치금을 보관하려 합니다. 특금법상 신고 요건과 가상자산이용자보호법상의 주요 규제는 무엇입니까?"
print(f"질문: {query_3}\n")

try:
    res_3 = graph.run(query_3)
    print(f"결과 상태: {res_3.get('status')}")
    if res_3.get("status") == "ok":
        print("\n[최종 생성 보고서 마크다운]")
        print("-" * 60)
        print(res_3.get("report"))
        print("-" * 60)
        print(f"디스클레이머 주입 여부: {res_3.get('disclaimer_injected')}")
    else:
        print(f"조기 종료 메시지: {res_3.get('message')}")
except Exception as e:
    import traceback
    print("오류 발생:")
    traceback.print_exc()

print("\n" + "=" * 80)
print("E2E TEST 4: 정상적인 금융 규제 질의 (P2P 연계대출)")
print("=" * 80)

query_4 = "온라인 플랫폼을 통해 대중의 자금을 모집하여 개인에게 대출을 연계해 주는 P2P 금융 서비스를 출시하려 합니다. 어떤 인가 및 등록 요건이 필요합니까?"
print(f"질문: {query_4}\n")

try:
    res_4 = graph.run(query_4)
    print(f"결과 상태: {res_4.get('status')}")
    if res_4.get("status") == "ok":
        print("\n[최종 생성 보고서 마크다운]")
        print("-" * 60)
        print(res_4.get("report"))
        print("-" * 60)
        print(f"디스클레이머 주입 여부: {res_4.get('disclaimer_injected')}")
    else:
        print(f"조기 종료 메시지: {res_4.get('message')}")
except Exception as e:
    import traceback
    print("오류 발생:")
    traceback.print_exc()

print("\nE2E 테스트 실행 종료.")
