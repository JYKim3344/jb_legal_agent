# 📸 프로젝트 진행사항 최종 스냅샷 (2026-06-06 21:00 KST)

> ✅ 이전 대화 transcript (1,103 steps, 80+ 사용자 메시지) 전체 직접 읽고 검증 완료.  
> Gemini 3.5 Flash → Claude Opus 4.6 전환 시점 기준.

---

## 1. 프로젝트 개요

**한국 금융 법률 규제 컴플라이언스 멀티에이전트 시스템 (MVP)**

4-에이전트 순차 파이프라인:
```
User Query
  → Agent 1 Clarifier  : 의도 분류 + 사실관계 JSON + RAG 검색 쿼리 재작성
  → Agent 2 Researcher  : 하이브리드 RAG (벡터 3중 검색 + 정적 매핑 + Source Hydration)
  → Agent 3 Attorney    : IRAC 추론 + 법조문 인용
  → Agent 4 Editor      : Python Regex 필터 (LLM 불필요) + 면책 고지 + MD 보고서
Final Report
```

---

## 2. 전체 대화 타임라인 요약

| 시간대 (KST) | Step 범위 | 핵심 진행 |
|-------------|-----------|----------|
| ~19:06 | 0~370 | 프론트엔드 UI 구축 (흰색/파란색 테마), 스트리밍 로딩문구 실시간화, RAG ID 한글 인용 변환 |
| 19:10~19:20 | 380~514 | 로컬 LLM 테스트 (토큰 절약), chunk_id 노출 버그 수정, Gemini 원복 |
| 19:24~19:38 | 524~720 | 답변 품질 검토, 추가 법령(12개) 벌크 인제스트, Gemini Resolver 로그 이슈 |
| 19:38~20:08 | 720~843 | 모델명 직접 지정 수정, 시스템 프롬프트 커스텀, 진행사항 커밋, Gemini API 키 전환 |
| 20:08~20:53 | 843~1044 | **RAG 시맨틱 갭 수정** — Query Rewriting, Source Hydration, Twin-Source, 한글화 4종 패치 |
| 20:53~21:00 | 1044~1099 | 최종 E2E 결과 검토, "안 되는건 안 되나보다" 평가, 모델 전환 |

---

## 3. Compaction Summary에서 빠졌던 중요 맥락

### (1) 프론트엔드 디자인 결정사항
- **테마**: 흰색 기반 + 파란색 포인트 (다크모드 ❌) — "합법적인건 약간 밝은 느낌이잖아" (step 250)
- **모델 선택 UI**: 삭제. Claude/Gemini 선택지 없이 하나만 (step 254)
- **퀵 카드 제거**: 처음부터 질문 입력창만 보이게 (step 258)
- **로딩 문구**: 초 단위 카운터 대신 실제 진행 단계 메시지로 교체 (step 309)
  - "사용자의 질문을 꼼꼼히 파악, 정리중입니다! 😊"
  - "관련 법령에서 해당 사항을 찾는 중입니다. 📚"
  - 등 부드러운 말투로 (step 309)

### (2) 사용자 규칙 (반드시 준수)
- **코드 수정 전 반드시 사전 승인 받을 것** (step 783, 948)
- **테스트는 사용자가 직접 할 것** — 임의로 API 호출 금지 (step 853)

### (3) RAG ID 노출 버그
- `[27b47322cdc4c030]` 같은 chunk_id가 최종 보고서에 그대로 노출되는 문제 발견 (step 394)
- → Editor의 `convert_citation_to_korean()` 함수에서 RAG ID 패턴을 빈 문자열로 치환하는 로직 추가

### (4) Gemini Resolver 로그 이슈
- `[Gemini Resolver] Mapped 'gemini 3.5 flash' -> 'gemini-3.5-flash'` 로그 노출 (step 763)
- 사용자: "눈속임만 하지말고 모델명 자체를 저걸로 하면 되는거 아님?" (step 772)
- → `.env`에서 직접 `gemini-3.5-flash`로 지정, resolver 호출 최소화

### (5) Gemini API 키 전환
- 다른 계정의 API 키로 교체 시 영향 여부 논의 (step 807)
- → 영향 없음, `.env`의 `GEMINI_API_KEY` 값만 바꾸면 됨

### (6) Claude vs Gemini 답변 비교
- 동일 질의에 Claude(로컬 CLI)와 Gemini로 각각 테스트 수행
- "확실히 클로드는 제미나이랑 말투부터 다르긴하다" (step 855 근처)
- 최종 시연은 **Gemini로 결정** (step 875)

### (7) "웹 오른쪽 위 컴플라이언스 라이브"
- 프론트엔드에 표시된 "Compliance Live" 뱃지에 대한 질문 (step 907)

### (8) 4종 패치 디자인 논의 과정
- 사용자가 먼저 "신용정보법/개인정보보호법이 3개(검색 결과) 중에 하나로 못 들어와서 그런 거 아닐까?" 라고 원인 추정 (step 950)
- 하드코딩 조건문 방식 제안 → 사용자가 "법률 하나하나 다 조건달면 곤란하겠는데?" 라고 피드백 (step 986)
- → 선언형 `TWIN_SOURCES` 맵 방식으로 방향 전환 (step 990)

---

## 4. 완료된 마일스톤 (전체)

| # | 마일스톤 | 상태 | 핵심 파일 |
|---|---------|------|----------|
| 1 | RAG 조립식 파서 & STO 가이드라인 적재 | ✅ | `rag/ingest.py` |
| 2-1 | 5대 금융 법령 벌크 인제스트 | ✅ | 국가법령정보센터 API |
| 2-2 | MAPPING_RULES 정적 매핑 확장 | ✅ | `rag/mapping.py` |
| 3 | FastAPI 서빙 인터페이스 | ✅ | `main.py` |
| 4 | 신선도 데몬 | ✅ | `daemons/freshness.py` |
| 5 | 최종 시나리오 배포 전 검증 | ✅ | `e2e_test.py` |
| 6 | Gemini API 연동 | ✅ | `config/gemini_runner.py` |
| 7 | RAG 시맨틱 갭 수정 4종 패치 | ✅ | 아래 상세 참조 |

---

## 5. Milestone 7 상세: RAG 시맨틱 갭 수정

### 근본 원인 4가지 및 해결

#### (1) Semantic Gap — Query Rewriting
- **원인**: "앱 목록 수집"과 "신용정보 제공" 간 의미 거리가 멀어 bge-m3 매칭 실패
- **해결**: [clarifier_system.txt](file:///home/applemango/workspace/jb_legal_agent/finance_ai/prompts/clarifier_system.txt) 프롬프트에 `rag_search_query` 필드 추가
- **효과**: Clarifier가 비즈니스 용어를 법률 용어로 변환 → 벡터 검색 정확도 향상

#### (2) Chunk Fragmentation — Source-level Hydration
- **원인**: 법령 일부 청크만 Hit → 핵심 조항(동의 의무 등) 누락
- **해결**: [researcher.py L71-100](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/researcher.py#L71-L100)에서 Hit된 소스의 형제 청크를 전부 강제 보강

#### (3) Twin-Source 연계 누락
- **원인**: 신용정보법이 Hit돼도 관련 개인정보보호법이 자동 보강되지 않음
- **해결**: `TWIN_SOURCES` 딕셔너리로 신용정보법↔개인정보보호법 쌍방향 매핑
- **설계 배경**: 사용자가 하드코딩 방식을 거부 → 선언형 매핑으로 전환 (step 986→990)
- **위치**: [researcher.py L52-69](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/researcher.py#L52-L69)

#### (4) LLM 메타데이터 인식 장벽
- **원인**: RAG 소스의 영문명(`Credit_Information_Act_Art_32`) 때문에 LLM이 한글 법령이 없다고 오판
- **해결**: [attorney.py L13-49](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/attorney.py#L13-L49)에서 `LAW_NAME_MAP` + `get_korean_source()` 함수로 한글 변환 후 LLM에 전달

---

## 6. 현재 파일별 상태

### 수정된 파일 (이번 세션에서)

| 파일 | 변경 내용 |
|------|----------|
| [schemas.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/schemas.py) | `Facts` 3필드 복원, `ClarifierOutput`에 `rag_search_query` 필드 추가 |
| [clarifier_system.txt](file:///home/applemango/workspace/jb_legal_agent/finance_ai/prompts/clarifier_system.txt) | Query Rewriting 지시 + `rag_search_query` 출력 포맷 |
| [clarifier.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/clarifier.py) | `rag_search_query` 파싱 → `ClarifierOutput` 전달 |
| [researcher.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/researcher.py) | 3중 분산 검색 + Source Hydration + Twin-Source + 하드코딩 제거 |
| [attorney.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/attorney.py) | `LAW_NAME_MAP` + `get_korean_source()` 한글 치환 |
| [test_guardrails.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/tests/test_guardrails.py) | Pydantic 구조 변경에 맞춰 테스트 데이터 동기화 |

### 변경 없는 주요 파일 (이전 마일스톤에서 완성)

| 파일 | 역할 |
|------|------|
| [editor.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/agents/editor.py) | Python Regex 필터 + 면책 고지 + 한글 인용 변환 + RAG ID 제거 |
| [graph.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/orchestrator/graph.py) | LangGraph 파이프라인 + NDJSON 스트리밍 |
| [main.py](file:///home/applemango/workspace/jb_legal_agent/main.py) | FastAPI 서버 + 신선도 데몬 + 프론트엔드 마운트 |
| [gemini_runner.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/config/gemini_runner.py) | Gemini API 직접 호출 (systemInstruction 지원) |
| [claude_runner.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/config/claude_runner.py) | Gemini → Ollama → Claude CLI 3중 폴백 |
| [mapping.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/rag/mapping.py) | 6개 비즈니스 유형별 정적 매핑 |
| [ingest.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/rag/ingest.py) | 국가법령정보센터 JSON → 조문별 청크 → ChromaDB 인제스트 |
| [freshness.py](file:///home/applemango/workspace/jb_legal_agent/finance_ai/daemons/freshness.py) | 법령 변경 감시 + 자동 재인덱싱 |

---

## 7. 현재 환경 설정 (.env)

```
USE_GEMINI_LLM=true              # ← 현재 활성 LLM
GEMINI_CLARIFIER_MODEL=gemini-3.5-flash
GEMINI_ATTORNEY_MODEL=gemini-3.5-flash
USE_LOCAL_LLM=false              # Ollama 비활성 (폴백 전용)
LOCAL_LLM_MODEL=qwen2.5:14b-instruct-q4_K_M
RETRIEVAL_THRESHOLD=0.35
```

---

## 8. 최종 E2E 테스트 결과 요약 (step 1052)

마지막 테스트 보고서에서:
- ✅ **자본시장법 제4조** (투자계약증권) 인용 출력됨
- ✅ **자본시장법 제55조** (손실보전 금지) 인용 + 형사처벌 언급
- ✅ **자본시장법 제445조** (벌칙) 인용
- ✅ **금융소비자보호법 제19조** (설명의무) 인용
- ✅ **금융소비자보호법 제22조** (오인 광고 금지) 인용
- ⚠️ **신용정보법/개인정보보호법**: "최소수집원칙 위반 소지 높으므로" 언급은 있으나 **구체적 조문 번호 인용이 약함** → "추가 분석 선행 필요" 한계 명시
  - 사용자 반응: "안 되는건 안 되나보다" (step 1052)

---

## 9. 다음 할 일 (TODO)

### 즉시 (서버 재기동 후)
1. **Uvicorn 재기동**: 최신 패치 반영
   ```bash
   source .venv/bin/activate
   .venv/bin/uvicorn main:app --host 127.0.0.1 --port 8080
   ```
2. **E2E 검증**: 개인정보/신용정보 질의 → `[신용정보법 제32조]`, `[개인정보보호법 제15조]` 구체적 인용 확인

### 검증 후
3. **Git 커밋 및 푸시**

---

## 10. 주의사항 (사용자 지시 기반)

> [!IMPORTANT]
> - **코드 수정 전 반드시 사전 승인 받을 것** (step 783, 948)
> - **테스트(API 호출)는 사용자가 직접 수행** — 임의 기동 금지 (step 853)
> - 하드코딩 땜질 금지 → 선언형 매핑만 사용 (step 986)
> - `.env` 파일 Git 커밋 금지
> - 시연은 **Gemini 기반**으로 진행 예정 (step 875)
