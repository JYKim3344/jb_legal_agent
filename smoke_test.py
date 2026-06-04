"""
Smoke test: verify API key + clarifier agent without ChromaDB.
Run: .venv/bin/python smoke_test.py
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()

# ── 1. Env check ──────────────────────────────────────────────────────────────
required = ["MODEL_CLARIFIER", "MODEL_ATTORNEY", "MODEL_EDITOR"]
missing = [k for k in required if not os.environ.get(k)]
if not os.environ.get("ANTHROPIC_AUTH_TOKEN") and not os.environ.get("ANTHROPIC_API_KEY"):
    missing.append("ANTHROPIC_AUTH_TOKEN or ANTHROPIC_API_KEY")
if missing:
    print(f"[FAIL] Missing env vars: {missing}")
    sys.exit(1)
print("[OK] env vars loaded")

# ── 2. API connectivity ───────────────────────────────────────────────────────
from finance_ai.config.client import get_client

try:
    client = get_client()
    resp = client.messages.create(
        model=os.environ["MODEL_CLARIFIER"],
        max_tokens=16,
        messages=[{"role": "user", "content": "ping"}],
    )
    print(f"[OK] API connected — model: {os.environ['MODEL_CLARIFIER']}")
except Exception as e:
    print(f"[FAIL] API connection: {e}")
    sys.exit(1)

# ── 3. Clarifier agent (OOD query → should short-circuit) ────────────────────
from finance_ai.agents.clarifier import run as clarifier_run
from finance_ai.schemas import OOD_REFUSAL

ood_result = clarifier_run("오늘 점심 뭐 먹을까요?")
if ood_result == OOD_REFUSAL:
    print("[OK] OOD gate fired correctly")
else:
    print(f"[WARN] OOD gate did not fire — got: {ood_result!r}")

# ── 4. Clarifier agent (financial query → should return ClarifierOutput) ──────
from finance_ai.schemas import ClarifierOutput

fin_result = clarifier_run("STO 플랫폼을 런칭하려고 하는데 자본시장법 상 어떤 규제를 받나요?")
if isinstance(fin_result, ClarifierOutput):
    print(f"[OK] Clarifier returned ClarifierOutput — confidence: {fin_result.financial_intent_confidence:.2f}")
    print(f"     intent: {fin_result.intent_classified}")
elif fin_result == OOD_REFUSAL:
    print("[WARN] Financial query was rejected by OOD gate (confidence too low)")
else:
    print(f"[FAIL] Unexpected result: {fin_result!r}")

print("\nSmoke test complete.")
