# AGENTS.md

> Project memory for Antigravity CLI. Read this fully before any task.
> 한국 금융 법률 규제 컴플라이언스 멀티에이전트 시스템 (MVP).
> Full design lives in `docs/financial_law_ai_agent_spec_v2.md` — that spec is the source of truth.

---

## 0. GROUND RULES

- 응답 언어: 한국어로 설명, 코드/주석/식별자는 영어.
- 이 파일과 스펙(`docs/...spec_v2.md`)이 충돌하면 **스펙이 우선**. 스펙을 바꿔야 한다고 판단되면 먼저 물어볼 것.
- **법률 자문 도메인**: 추측·환각 절대 금지. 근거(RAG chunk_id / 조문)가 없으면 "모른다"고 출력하도록 구현.
- 작업 전 항상 영향 범위를 먼저 설명하고, 큰 변경은 승인 후 진행.
- 비밀키(`ANTHROPIC_API_KEY` 등)는 절대 코드/로그/커밋에 남기지 말 것. `.env`만 사용.

---

## 1. ARCHITECTURE (4-agent sequential pipeline)

```
User Query
  -> Agent 1 Clarifier  (MODEL_CLARIFIER) : intent + facts JSON, confidence gate >=0.8
  -> Agent 2 Researcher (local Hybrid RAG): vector + static map + retrieval gate
  -> Agent 3 Attorney   (MODEL_ATTORNEY)  : IRAC reasoning, mandatory citations
  -> Agent 4 Editor     (MODEL_EDITOR)    : firewall + disclaimer + MD report
Final Report
```

Orchestration: LangGraph (preferred) 또는 CrewAI. 각 에이전트는 독립 모듈 + 명확한 입출력 스키마.

---

## 2. PROJECT STRUCTURE (target)

```
finance_ai/
  config/models.py        # MODEL_CLARIFIER / MODEL_ATTORNEY / MODEL_EDITOR (env resolved)
  agents/
    clarifier.py          # Agent 1
    researcher.py         # Agent 2 (RAG + static mapping + gate)
    attorney.py           # Agent 3 (IRAC)
    editor.py             # Agent 4 (firewall + disclaimer)
  rag/
    embed.py              # bge-m3 (CPU default)
    store.py              # Chroma client
    mapping.py            # MAPPING_RULES static dict
    ingest.py             # chunk + embed + index, updated_at metadata
  orchestrator/graph.py   # LangGraph wiring + short-circuit gates
  daemons/freshness.py    # 국가법령정보센터 API diff -> re-index
  prompts/                # system prompts (versioned, plain text)
  tests/
  docs/financial_law_ai_agent_spec_v2.md
  .env.example
  docker-compose.yml
```

---

## 3. ENVIRONMENT

- OS: WSL2 Ubuntu 22.04. GPU: RTX 5070 Ti 16GB.
- Python: use venv. `python -m venv .venv && source .venv/bin/activate`.
- ChromaDB: docker-compose, persist at `/chroma/chroma` with `IS_PERSISTENT=TRUE`.
- Local LLM (offline validation only): `ollama run qwen2.5:14b-instruct-q4_K_M`.

### Required env (.env)
```
ANTHROPIC_API_KEY=
MODEL_CLARIFIER=
MODEL_ATTORNEY=
MODEL_EDITOR=
LOCAL_DB_PATH=/home/user/projects/finance_ai/data/db
RETRIEVAL_THRESHOLD=0.35
```

---

## 4. HARD CONSTRAINTS (do not violate)

- **Model strings**: never hardcode raw API model names. Resolve only from `config/models.py`.
- **VRAM 16GB**: bge-m3 runs on CPU (`device='cpu'`). Do not load qwen2.5:14b and bge-m3 on GPU simultaneously.
- **Context budget**: chunk -> top-5 -> compress to <20K tokens per call.
- **Citations**: Agent 3 every `<rule>`/`<analysis>` must cite `[chunk_id | Act/Article]`. Agent 4 strips uncited claims.
- **Disclaimer**: Agent 4 must inject the 면책 고지 template (see spec §3) into every final report.

---

## 5. GUARDRAILS (must implement, with tests)

1. **OOD gate** (Agent 1): `financial_intent_confidence < 0.8` -> short-circuit, return fixed refusal message.
2. **Retrieval gate** (Agent 2): max top-5 similarity `< RETRIEVAL_THRESHOLD` -> short-circuit to expert-review message.
3. **Merge policy** (Agent 2): static-mapping chunks first; vector chunks after; dedup by `chunk_id`, static wins on conflict.
4. **Citation enforcement** (Agent 3/4).
5. **Resilient parsing**: always provide regex/BeautifulSoup fallback parser. Never let a parse error crash the pipeline.
6. **Freshness daemon**: on text diff vs 국가법령정보센터 API -> re-chunk + re-embed + flag stale.

---

## 6. CODING CONVENTIONS

- Type hints + pydantic models for every inter-agent payload.
- Pure functions for gates; side-effect-free where possible.
- Each agent: single public `run(input) -> output` entrypoint.
- Logging: structured, never log secrets or full user PII.
- Errors fail loud in dev, fail safe (refusal message) in the pipeline.

---

## 7. TESTING

- `pytest`. Every guardrail (§5) needs a unit test.
- Mock API calls in tests — no live model calls in CI.
- Run before declaring done: `pytest -q`.

---

## 8. WORKFLOW

1. Read the relevant spec section before coding.
2. Propose a short plan (files touched, approach) for non-trivial tasks.
3. Implement incrementally; keep diffs focused.
4. Add/adjust tests in the same change.
5. Run `pytest -q` and report results.
6. Never commit secrets; update `.env.example` if a new var is introduced.

---

## 9. CURRENT STATUS (2026-06-04)

### 완료
- GitHub private repo: https://github.com/JYKim3344/jb_legal_agent
- `finance_ai/` 전체 스캐폴딩 완성 (schemas, config, agents 4개, rag, orchestrator, daemons, prompts, tests)
- pytest 9/9 통과 (가드레일 5종 유닛 테스트)
- ChromaDB Docker 실행 중 (localhost:8000), `finance_law` collection 생성됨
- Anthropic API 연결 확인, 스모크 테스트 통과 (OOD gate + Clarifier 동작)

### 환경
```bash
# venv 활성화
source .venv/bin/activate

# ChromaDB 시작 (프로젝트 루트에서)
sudo docker compose up -d

# 테스트
.venv/bin/python -m pytest finance_ai/tests/ -q

# 스모크 테스트 (API + Clarifier)
.venv/bin/python smoke_test.py
```

### 사용 가능한 모델 (현재 API 키 기준)
| 역할 | 모델 |
|------|------|
| MODEL_CLARIFIER | claude-sonnet-4-6 |
| MODEL_ATTORNEY | claude-opus-4-8 |
| MODEL_EDITOR | claude-sonnet-4-6 |
> Haiku 계열은 이 키로 접근 불가 (403).

---

## 10. TODO (우선순위 순)

- [ ] **법령 문서 인제스트** — 자본시장법 등 실제 텍스트를 chunk → bge-m3 embed → ChromaDB index (`rag/ingest.py` 활용)
- [ ] **국가법령정보센터 API 연동** — 법령 자동 수집 (LAW_API_KEY 발급 필요, `.env`의 `LAW_API_KEY` 항목)
- [ ] **MAPPING_RULES 실데이터 채우기** — `rag/mapping.py`의 placeholder 텍스트 → 실제 조문 텍스트
- [ ] **신선도 데몬 활성화** — `daemons/freshness.py` 실제 연동
- [ ] **엔드-투-엔드 파이프라인 테스트** — Agent 1→2→3→4 실제 실행 및 결과 검증
