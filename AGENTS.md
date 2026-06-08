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

## 9. CURRENT STATUS (2026-06-06)

### 완료
- GitHub private repo: https://github.com/JYKim3344/jb_legal_agent
- `finance_ai/` 전체 스캐폴딩 완성
- pytest 9/9 통과 (가드레일 5종 유닛 테스트)
- **RAG 조립식 파서 및 STO 가이드라인 적재 (Milestone 1)**: 완료.
- **5대 금융 법령 벌크 인제스트 완료 (Milestone 2-1)**: 완료.
- **MAPPING_RULES 정적 매핑 확장 완료 (Milestone 2-2)**: 완료.
- **E2E 테스트 최종 구동 및 검증**: 로컬 Ollama (`qwen2.5:1.5b-instruct` 임시 테스트 모델 기동)를 통해 성공적으로 완료. `test_results_before.log`로 보존 완료.
- **토큰 사용량 절약 전략 적용 및 비교**: RAG Top-K를 5에서 3으로 조율하고, `Editor` (Agent 4)의 LLM API 호출을 deterministic Python Regex 필터 코드로 100% 대체함. 결과적으로 **질의당 LLM API 호출을 3회에서 2회로 축소**하고, 에디터 토큰 소모율 100% 절감, 추론 소요 시간을 4.5분에서 **40초 내외**로 약 85% 단축 성공. 결과는 `test_results_after.log` 및 `test_comparison_report.md`에 상세 기록.
- **FastAPI 서빙 인터페이스 구축 (Milestone 3)**: `main.py` 구축 완료. `127.0.0.1:8080/compliance` 엔드포인트 제공. `health` 체크 및 OOD / 정상 질의 테스트 200 OK 검증 완료.
- **신선도 데몬 활성화 (Milestone 4)**: `main.py` 구동 시 FastAPI `lifespan` 이벤트를 통해 `freshness.run_daemon` 감시 루프가 백그라운드 데몬 스레드로 자동 기동하여 실시간 감시를 수행하도록 연동 완료 (DRF API GET 호출 연동 검증).
- **최종 시나리오 배포 전 검증 (Milestone 5)**: 종합 시나리오 가동 및 pre-deploy 체크리스트 전체 검수 완료.
- **Qwen 14B 모델 전환 및 파이프라인 강인화**: 로컬 LLM인 `qwen2.5:14b-instruct-q4_K_M`로 전면 교체 완료. 출력 한도 `num_predict: 2048` 설정으로 끊김 현상 방지 및 XML 파서 누락에 대응하는 fail-safe 복원 로직 추가.
- **최종 출력 가독성 개선 및 한글 의견서 템플릿**: 에디터 필터를 문단(`\n\n`) 기반으로 교정하여 중간 줄바꿈에 의한 본문 소실 차단. 시각적 가치 극대화를 위해 이모지, 구분선 및 한글 의견서 레이아웃으로 출력 포맷 변경 완료.
- **Gemini API 연동 (Milestone 6)**: `config/gemini_runner.py` 신설. Google Generative Language API 직접 호출 (`systemInstruction` 지원). `claude_runner.py`에 `USE_GEMINI_LLM=true` 분기 추가로 Gemini/Ollama/Claude 3중 폴백 구조 완성. `.env`에서 `GEMINI_CLARIFIER_MODEL`, `GEMINI_ATTORNEY_MODEL` 개별 설정 가능.
- **프론트엔드 스트리밍 UI 구축**: `static/index.html` + `public/` 에셋. FastAPI `/compliance` 엔드포인트의 NDJSON 스트리밍을 실시간 소비하여 단계별 로딩 애니메이션(Clarifier→Researcher→Attorney→Editor) 표시 후 최종 마크다운 보고서 렌더링. `main.py`에서 `StaticFiles` 마운트.
- **RAG 시맨틱 갭 수정 4종 패치 (Milestone 7)**: 개인정보/신용정보 관련 질의에서 RAG 매칭률이 낮던 근본 원인 4가지를 체계적으로 해결:
  1. **Query Rewriting**: `clarifier_system.txt` 프롬프트에 `rag_search_query` 필드 추가. 비즈니스 용어("앱 목록 수집", "원금 보장")를 법률 용어("개인신용정보 수집·이용 요건", "손실보전 금지")로 변환하여 bge-m3 벡터 매칭률 향상.
  2. **3중 분산 검색**: `researcher.py`에서 (1)구조화된 Facts 검색 k=4, (2)AI 재작성 법률 쿼리 검색 k=5, (3)원문 사용자 쿼리 검색 k=4 — 세 채널 결과를 dedup 병합.
  3. **Source-level Hydration + Twin-Source**: 벡터 검색으로 Hit된 법령 소스의 모든 형제 청크를 동적 보강하고, `TWIN_SOURCES` 맵을 통해 신용정보법↔개인정보보호법 쌍둥이 조문을 세트로 강제 병합. 한글/영문 소스명 양방향 매핑 완비.
  4. **Attorney 소스명 한글 치환**: `attorney.py`의 `LAW_NAME_MAP`을 통해 RAG 메타데이터의 영문 소스명(`Credit_Information_Act_Art_32`)을 한글(`신용정보법 제32조`)로 변환하여 LLM에 전달. LLM이 "관련 근거 없음"으로 오판하는 현상 차단.

### 환경
```bash
source .venv/bin/activate
sudo docker compose up -d              # ChromaDB (프로젝트 루트에서)
.venv/bin/python -m pytest finance_ai/tests/ -q
.venv/bin/python smoke_test.py         # API + Clarifier 확인
.venv/bin/python e2e_test.py           # E2E 통합 테스트 (로컬 쉘 권장)
.venv/bin/uvicorn main:app --host 127.0.0.1 --port 8080 # API + 데몬 실시간 기동
```

### 현재 활성 LLM 설정 (.env 기준)
- `USE_GEMINI_LLM=true` → Gemini API 활성 (기본 경로)
- `GEMINI_CLARIFIER_MODEL=gemini-3.5-flash`
- `GEMINI_ATTORNEY_MODEL=gemini-3.5-flash`
- `USE_LOCAL_LLM=false` → Ollama 비활성 (폴백 전용)
- MODEL_EDITOR: Python Regex Parser로 대체 완료 (LLM 불필요)

### TODO (우선순위 순)
- [x] **E2E 테스트 최종 구동 및 검증**
- [x] **FastAPI 서빙 인터페이스 구축 (Milestone 3)**
- [x] **신선도 데몬 활성화 (Milestone 4)**
- [x] **최종 시나리오 배포 전 검증 (Milestone 5)**
- [x] **Qwen 14B 다운로드 완료 시 스위칭**: `.env` 및 `claude_runner.py` 연동 완료. 파이프라인 최적화 완료.
- [x] **Gemini API 연동 (Milestone 6)**: `gemini_runner.py` + `claude_runner.py` 3중 폴백 완성.
- [x] **RAG 시맨틱 갭 수정 4종 패치 (Milestone 7)**: Query Rewriting, 3중 분산 검색, Source/Twin Hydration, 소스명 한글화.
- [ ] **최종 E2E 검증 (서버 재기동 후)**: Uvicorn 재기동 → 개인정보/신용정보 질의에 `[신용정보법 제32조]`, `[개인정보보호법 제15조]` 등 구체적 인용 출력 확인.
- [ ] **Git 커밋 및 푸시**: 최종 검증 완료 후 형상 관리.


