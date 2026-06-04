# TECHNICAL SPECIFICATION: KOREAN FINANCIAL LAW REGULATORY ASSISTANT (MVP)

> Document Version: 2.0.0 (Revised)
> Target Audience: System Architects, AI Engineers, Dev Agents
> System Goal: Deploy an API-driven Korean Financial Law regulatory compliance system using a Chatlaw-style multi-agent workflow and IRAC-structured reasoning, without early post-training.

---

## 0. CHANGELOG (v1.0.0 -> v2.0.0)

- Fixed CUDA verification snippet (`is-available` -> `is_available`, broken f-string).
- Replaced ambiguous `python 71520 (Virtual Environment)` with real venv commands.
- Fixed ChromaDB docker persistence path + env vars.
- Centralized model identifiers as aliases (avoid hardcoding API model strings).
- Added RAG retrieval-confidence gate (short-circuit on low similarity).
- Defined static-mapping vs vector-search merge/priority policy.
- Upgraded legislation freshness daemon: diff + re-index trigger (not just timestamp).
- Enforced citation (chunk_id / article number) in IRAC output.
- Hardened VRAM concurrency policy (embedding on CPU by default).
- Added mandatory legal disclaimer template (변호사법 risk mitigation).

---

## 1. MODEL ALIASING (READ FIRST)

> Do NOT hardcode raw API model strings across the codebase. Resolve them ONCE from config/env.
> Verify each identifier against the live provider catalog before deploy; a wrong string yields `404 model_not_found`.

```python
# config/models.py  (single source of truth)
MODEL_CLARIFIER = os.environ["MODEL_CLARIFIER"]   # fast classifier (e.g. Haiku tier)
MODEL_ATTORNEY  = os.environ["MODEL_ATTORNEY"]    # deep reasoning (e.g. Opus tier)
MODEL_EDITOR    = os.environ["MODEL_EDITOR"]      # synthesis/firewall (e.g. Sonnet tier)
```

---

## 2. SYSTEM ARCHITECTURE & DATAFLOW

Sequential multi-agent chain (orchestrated via LangGraph or CrewAI) using commercial API reasoning + a fast local Hybrid RAG.

```
[User Query]
   |
Agent 1: Financial Query Assistant (MODEL_CLARIFIER)
   |   -> classify intent, extract core facts, confidence gate (>=0.8)
Agent 2: Regulatory Researcher (Local Hybrid RAG)
   |   -> vector search + static rule mapping + retrieval gate
Agent 3: Compliance Attorney (MODEL_ATTORNEY)
   |   -> IRAC reasoning with mandatory citations
Agent 4: Compliance Editor & Firewall (MODEL_EDITOR)
   |   -> risk-language filter + disclaimer injection + MD report
[Final Regulatory Compliance Report]
```

---

## 3. AGENT COMPONENT SPECIFICATIONS

### Agent 1: Financial Query Assistant (Interactive Clarifier)

- LLM Engine: `MODEL_CLARIFIER`
- Task: classify business intent (STO, fractional investment, P2P lending, ...) and interactively extract three core facts:
  1. **Asset Type**: investment-contract securities, digital assets, synthetic/new securities.
  2. **Cash Flow / Tokenomics**: custody location (bank trust, external ledger), dividend mechanism.
  3. **License State**: status of Financial Regulatory Sandbox application.
- **OOD / Confidence Gate**: if `financial_intent_confidence < 0.8`, short-circuit the pipeline and return:
  `"This assistant only supports financial regulatory compliance queries."`
- Output: strict JSON.

```json
{
  "intent_classified": "STO_Platform_Launch",
  "financial_intent_confidence": 0.94,
  "facts": {
    "asset_type": "Real_Estate_Fractional_Ownership",
    "cash_flow": "Third_party_trust_account_deposit",
    "license_state": "None_Applying_for_SandBox"
  },
  "is_complete": true,
  "follow_up_question": null
}
```

### Agent 2: Regulatory Researcher (Hybrid RAG Router)

- Local Engines: `bge-m3` embedding + Vector DB (Chroma/FAISS) + JSON static mapping directory.
- Task:
  1. Vector search using Agent 1's JSON payload over local FSC guidelines, legislative bills, precedents.
  2. **Deterministic Fallback Routing**: static key-value map force-includes vital regulatory excerpts.
- **Retrieval Confidence Gate (NEW)**: if the max similarity of top-5 chunks `< RETRIEVAL_THRESHOLD` (start at 0.35 cosine, tune empirically), do NOT proceed to IRAC. Return:
  `"관련 규정을 확정적으로 찾지 못했습니다. 전문가(변호사) 검토가 필요합니다."`
  This prevents Agent 3 from fabricating IRAC over irrelevant chunks (the highest-risk hallucination path).
- **Merge / Priority Policy (NEW)**:
  - Static-mapping chunks are ALWAYS appended (regulatory must-includes).
  - Vector-search chunks are appended after.
  - Deduplicate by `chunk_id`; on conflict, the static-mapping version wins.
  - Final context = dedup(static ++ vector), capped at top-K after re-ranking.

```python
MAPPING_RULES = {
    "token_security": ["Capital_Markets_Act_Art_4", "FSC_STO_Guidelines_2024.txt"],
    "private_equity": ["Capital_Markets_Act_Art_9_Sec_19", "FPE_Consultation_Manual.txt"],
}
```

### Agent 3: Compliance Attorney (IRAC Reasoning Engine)

- LLM Engine: `MODEL_ATTORNEY`
- Task: strict deductive legal reasoning via IRAC (Issue, Rule, Analysis, Conclusion).
- **Citation enforcement (NEW)**: every `<rule>` and `<analysis>` claim MUST cite a source `chunk_id` and/or statutory article number. Uncited rules are flagged and stripped by Agent 4.

```txt
<system_prompt>
You are the lead regulatory lawyer specializing in Korean Financial Law.
Analyze the user's business model STRICTLY using the retrieved RAG documents.
Adopt the IRAC format exactly. Do not hallucinate or invent regulatory paths.
Every Rule and Analysis statement MUST include a citation: [chunk_id | Act/Article].
If the RAG context is insufficient, say so explicitly instead of guessing.
</system_prompt>

<output_structure>
<issue>Core regulatory challenge</issue>
<rule>Governing provisions / FSC announcements / guidelines  [with citations]</rule>
<analysis>Step-by-step comparison of user Facts vs Rules  [with citations]</analysis>
<conclusion>Actionable mitigations, sandbox options, license requirements</conclusion>
</output_structure>
```

### Agent 4: Compliance Editor & Firewall (Synthesizer)

- LLM Engine: `MODEL_EDITOR`
- Task:
  1. Scan Agent 3 output for non-compliant bypass suggestions (unregulated loopholes, evading FSC monitors).
  2. Strip any uncited Rule/Analysis claims.
  3. **Force-inject the standard disclaimer (template below).**
  4. Format final output as a clean markdown compliance report.

#### Mandatory Disclaimer Template (NEW — 변호사법 risk mitigation)

```md
> **⚠️ 면책 고지**: 본 답변은 일반적인 규제 정보 제공을 목적으로 하며 법적 자문(legal advice)이
> 아닙니다. 실제 사업 추진 전 반드시 자격을 갖춘 변호사 및 금융 당국(FSC)의 공식 검토를
> 받으시기 바랍니다. 본 시스템의 출력에 근거한 의사결정의 책임은 이용자에게 있습니다.
> (참조 법령은 작성 시점 기준이며 개정되었을 수 있습니다.)
```

---

## 4. LOCAL DEVELOPMENT SPECIFICATION

- Dev Hardware: AMD Ryzen 7800X3D | RTX 5070 Ti (16GB VRAM) | 32GB DDR5 | WSL2 Ubuntu 22.04 LTS

### A. Local Unit Verification & Embeddings

Core reasoning is API-driven; local validation handles schema + vectorization. Bind PyTorch to CUDA under WSL2.

```bash
# 1. Offline validation model
ollama run qwen2.5:14b-instruct-q4_K_M   # ~9.5GB VRAM

# 2. Create & activate a virtual environment
python -m venv .venv
source .venv/bin/activate

# 3. Verify CUDA binding (fixed snippet)
python -c "import torch; print(f'CUDA Available: {torch.cuda.is_available()}, Device: {torch.cuda.get_device_name(0)}')"
```

### B. WSL2 Network & Database Config

```bash
# ~/.bashrc exports
export ANTHROPIC_API_KEY="your-api-key-here"
export LOCAL_DB_PATH="/home/user/projects/finance_ai/data/db"
export RETRIEVAL_THRESHOLD="0.35"
```

```yaml
# docker-compose.yml  (fixed persistence path)
version: '3.9'
services:
  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "8000:8000"
    environment:
      - IS_PERSISTENT=TRUE
      - PERSIST_DIRECTORY=/chroma/chroma
    volumes:
      - /home/user/projects/finance_ai/data/chromadb:/chroma/chroma
```

---

## 5. AGENT DEVELOPMENT & ENGINEERING TIPS

1. **Avoid Knowledge Graphs early**: skip Neo4j during MVP; use the static dictionary (`MAPPING_RULES`) for hard-linked rules.
2. **Context Compaction**: do not dump full Acts into `MODEL_ATTORNEY`. Chunk, fetch top-5, compress to <20K tokens per call to cut latency/cost.
3. **XML/JSON Parse Safeguards**: API models occasionally break tag closure. Use a regex/BeautifulSoup fallback parser.

---

## 6. HALLUCINATION GUARDRAILS & FAIL-SAFE POLICIES

### A. Out-of-Date RAG Sources
- Risk: Korean financial acts revise rapidly; the model treats RAG text as ground truth and produces structurally perfect but legally invalid advice.
- Mitigation: enforce `updated_at` on every vector. **Daemon (upgraded)**: compare local files against the Korea Ministry of Government Legislation (국가법령정보센터) API; on a text **diff**, trigger re-chunking + re-embedding of the affected document, then flag stale answers.

### B. Out-of-Distribution (OOD) Queries
- Risk: non-financial queries (divorce, criminal law) make the model strain a financial relation.
- Mitigation: Agent 1 confidence gate (<0.8 -> short-circuit). See Section 3.

### C. Low-Relevance Retrieval (NEW)
- Risk: vector search returns weakly related chunks; Agent 3 builds a plausible but baseless IRAC.
- Mitigation: Agent 2 retrieval gate (`< RETRIEVAL_THRESHOLD` -> short-circuit to expert-review message).

### D. Uncited Reasoning (NEW)
- Risk: model asserts rules with no source.
- Mitigation: citation enforcement in Agent 3 + stripping in Agent 4.

---

## 7. SYSTEM & HARDWARE CONSTRAINT RISKS

### A. WSL2 CUDA Memory Throttling (16GB limit)
- Risk: qwen2.5:14b (INT4, ~9.5GB) + bge-m3 concurrently can breach 16GB VRAM.
- Impact: driver offloads to system RAM (PCIe bottleneck) -> token gen ~100x slower -> timeouts.
- Mitigation (default, not optional):
  - `OLLAMA_NUM_PARALLEL=1`
  - constrain local context to ~2K tokens
  - **run bge-m3 embedding on CPU by default** (`device='cpu'`); only move to GPU in isolated batch jobs when the LLM is not loaded.

### B. Commercial API Output Mutation
- Risk: silent upstream model patches degrade prompt-following -> parser crashes.
- Mitigation: resilient regex/parsing fallbacks; pin/alias model strings (Section 1).

```python
def parse_output(raw_text):
    try:
        return re.search(r'<issue>(.*?)</issue>', raw_text, re.DOTALL).group(1)
    except AttributeError:
        lines = raw_text.split('\n')
        # fallback: keyword/line-split extraction
        ...
```

---

## 8. PRE-DEPLOY CHECKLIST

- [ ] All 3 model aliases resolve to valid live identifiers.
- [ ] CUDA verification snippet runs without SyntaxError.
- [ ] ChromaDB persists across container restart.
- [ ] Agent 1 confidence gate fires on non-financial input.
- [ ] Agent 2 retrieval gate fires on irrelevant query.
- [ ] IRAC output contains citations; Agent 4 strips uncited claims.
- [ ] Disclaimer present in every final report.
- [ ] Legislation diff daemon triggers re-index on source change.
