# CLAUDE.md

> Project memory for Claude Code. Read this fully before any task.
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
  -> Agent 4 Editor      (MODEL_EDITOR)    : firewall + disclaimer + MD report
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
- Verify CUDA: `python -c "import torch; print(f'CUDA Available: {torch.cuda.is_available()}, Device: {torch.cuda.get_device_name(0)}')"`
- ChromaDB: docker-compose, persist at `/chroma/chroma` with `IS_PERSISTENT=TRUE`.
- Local LLM (offline validation only): `ollama run qwen2.5:14b-instruct-q4_K_M`.

### Required env (.env)
```
ANTHROPIC_API_KEY=
MODEL_CLARIFIER=        # verify against live catalog before use
MODEL_ATTORNEY=
MODEL_EDITOR=
LOCAL_DB_PATH=/home/user/projects/finance_ai/data/db
RETRIEVAL_THRESHOLD=0.35
```

---

## 4. HARD CONSTRAINTS (do not violate)

- **Model strings**: never hardcode raw API model names. Resolve only from `config/models.py`. A wrong string = `404 model_not_found`.
- **VRAM 16GB**: do not load qwen2.5:14b and bge-m3 on GPU simultaneously. bge-m3 runs on CPU by default (`device='cpu'`). `OLLAMA_NUM_PARALLEL=1`, local context <=2K.
- **Context budget**: never dump full Acts into the LLM. Chunk -> top-5 -> compress to <20K tokens per call.
- **Citations**: Agent 3 every `<rule>`/`<analysis>` must cite `[chunk_id | Act/Article]`. Agent 4 strips uncited claims.
- **Disclaimer**: Agent 4 must inject the 면책 고지 template (see spec §3) into every final report. 변호사법 risk.

---

## 5. GUARDRAILS (must implement, with tests)

1. **OOD gate** (Agent 1): `financial_intent_confidence < 0.8` -> short-circuit, return fixed refusal message.
2. **Retrieval gate** (Agent 2): max top-5 similarity `< RETRIEVAL_THRESHOLD` -> short-circuit to expert-review message. (가장 위험한 환각 경로 차단)
3. **Merge policy** (Agent 2): static-mapping chunks always appended first; vector chunks after; dedup by `chunk_id`, static wins on conflict.
4. **Citation enforcement** (Agent 3/4).
5. **Resilient parsing**: XML/JSON outputs may break tag closure — always provide regex/BeautifulSoup fallback parser. Never let a parse error crash the pipeline.
6. **Freshness daemon**: compare local docs vs 국가법령정보센터 API; on text diff -> re-chunk + re-embed + flag stale.

---

## 6. CODING CONVENTIONS

- Type hints + pydantic models for every inter-agent payload (strict JSON contracts).
- Pure functions for gates; side-effect-free where possible for testability.
- Each agent: single public `run(input) -> output` entrypoint.
- Logging: structured, but never log secrets or full user PII.
- Errors fail loud in dev, fail safe (refusal message) in the pipeline.

---

## 7. TESTING

- `pytest`. Every guardrail (§5) needs a unit test.
- Mock API calls in tests — no live model calls in CI.
- Golden tests: known financial query -> expected intent JSON; non-financial -> refusal.
- Run before declaring done: `pytest -q`.

---

## 8. WORKFLOW FOR CLAUDE CODE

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
- `ANTHROPIC_AUTH_TOKEN` SDK 네이티브 처리로 수정 — Bearer 헤더 올바르게 전송
- MAPPING_RULES 인텐트 키워드 매칭 버그 수정 (`_resolve_mapping_key` 추가)
- **RAG 조립식 파서 및 STO 가이드라인 적재 (Milestone 1)**: 항/호/목 구조를 조립하는 `_assemble_jomun_content` 구현으로 제4조 검색 순위 정상화. STO 가이드라인 수동 적재 완료.
- **5대 금융 법령 벌크 인제스트 완료 (Milestone 2-1)**: 가상자산이용자보호법, 온라인투자연계금융업법(P2P), 금융소비자보호법, 특금법, 전자금융거래법의 278개 신규 청크 ChromaDB 적재 완료 (`Total count: 2484`).
- **MAPPING_RULES 정적 매핑 확장 완료 (Milestone 2-2)**: 신규 법령의 핵심 조항(특금법 7조, 금소법 19조 등)을 각 인텐트에 바인딩 완료.
- **E2E 테스트 시나리오 확장**: 가상자산사업자(VASP) 및 P2P 중개 플랫폼 시나리오를 e2e_test.py에 신규 추가 완료.

### 환경
```bash
source .venv/bin/activate
sudo docker compose up -d              # ChromaDB (프로젝트 루트에서)
.venv/bin/python -m pytest finance_ai/tests/ -q
.venv/bin/python smoke_test.py         # API + Clarifier 확인
.venv/bin/python e2e_test.py           # E2E 통합 테스트 (로컬 쉘 권장)
```

### 사용 가능한 모델
- MODEL_CLARIFIER: claude-sonnet-4-6
- MODEL_ATTORNEY: claude-opus-4-8
- MODEL_EDITOR: claude-sonnet-4-6

### 인증
- `ANTHROPIC_AUTH_TOKEN` → SDK가 `Authorization: Bearer` 헤더로 자동 처리
- `ANTHROPIC_API_KEY` → Antigravity CLI용. 두 변수 중 하나만 있으면 동작.

### TODO (우선순위 순)
- [ ] **E2E 테스트 최종 구동 및 검증**: 로컬 쉘에서 `e2e_test.py`를 가동하여 새 법령들이 리포트에 정상 인용되는지 최종 확인.
- [ ] **FastAPI 서빙 인터페이스 구축 (Milestone 3)**: compliance query용 FastAPI 엔드포인트 구현 및 ChromaDB 재시작 후 데이터 지속성 검증.
- [ ] **신선도 데몬 활성화 (Milestone 4)**: `daemons/freshness.py` 실제 연동 및 실시간 검증.
- [ ] **최종 시나리오 배포 전 검증 (Milestone 5)**: 종합 시나리오 가동 및 pre-deploy 체크리스트 검수.

---

## 10. PRE-DEPLOY CHECKLIST (mirror of spec §8)

- [ ] Model aliases resolve to valid live identifiers.
- [ ] CUDA snippet runs without SyntaxError.
- [ ] ChromaDB persists across restart.
- [ ] Agent 1 OOD gate fires on non-financial input.
- [ ] Agent 2 retrieval gate fires on irrelevant query.
- [ ] IRAC contains citations; Agent 4 strips uncited claims.
- [ ] Disclaimer present in every final report.
- [ ] Freshness daemon triggers re-index on source change.
- [ ] `pytest -q` all green.
