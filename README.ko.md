<div align="center">

<a href="https://agent.hanjeok.com"><img src="docs/media/hanjeok-guide.jpg" alt="한적 에이전트 — 카드를 든 초록 잎새 캐릭터와 그 아래 이름, 주소 agent.hanjeok.com" width="820"></a>

# 한적 에이전트

**어디가 붐비는지 묻고, 그 답이 어디에서 왔는지 봅니다.**

[한적](https://hanjeok.com) 서비스의 여행 안내 에이전트입니다. 찾아보는 단계를 화면에 보여 주고,<br/>
그 질문에서 실제로 가져온 것만 인용해 답합니다.

[English](./README.md) · **한국어** · [日本語](./README.ja.md) · [中文](./README.zh.md)

[![데모](https://img.shields.io/badge/데모-agent.hanjeok.com-172033?style=for-the-badge&logo=googlechrome&logoColor=white)](https://agent.hanjeok.com/ko/ask)

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Deep Agents](https://img.shields.io/badge/Deep_Agents-0.7.46-161F34)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?logo=langchain&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-003B57?logo=sqlite&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)
![Render](https://img.shields.io/badge/Render_Free-000000?logo=render&logoColor=white)
![Cloudflare Pages](https://img.shields.io/badge/Cloudflare_Pages-F38020?logo=cloudflarepages&logoColor=white)

</div>

<br/>

<div align="center">

<a href="docs/media/hanjeok-guide.mp4"><img src="docs/media/hanjeok-guide.gif" alt="공개 사이트에서 질문을 한다. 단계가 하나씩 나타나고, 인용 칩이 붙은 답이 나오고, 순위대로 놓인 대안의 경로와 평가 표가 이어진다." width="760"></a>

<sub>이전 배포에서 촬영한 20초 데모입니다. 현재 구조와 검증 결과는 아래 문서를 참고하세요.</sub>

</div>

<br/>

## 🆕 v1.1.0에서 달라진 점

**LangGraph가 전체 흐름을 맡고, 비교 질문의 조사에 Deep Agents를 사용합니다.** 식별된 서로 다른 장소가 2개 이상이거나 날짜가 2개 이상이면 새 조사 경로로 들어갑니다. 그 외 질문은 기존 조회 루프를 사용합니다.

<p align="center"><img src="docs/images/guide/deep-agents-evolution.png" alt="귀여운 3D 잎새 캐릭터로 비교한 도입 전후. 기존 LangGraph 조회 루프에 Deep Agents 조사 부모와 선택적 자식이 추가됐고, SQLite와 NVIDIA, 근거 검증과 SSE는 공통으로 유지된다." width="1000"></p>

<p align="center"><img src="docs/images/guide/tech-logos.svg" alt="Deep Agents, LangGraph, FastAPI, NVIDIA, SQLite, Python, Next.js" width="1000"></p>

| 구분 | 이전 | 현재 |
| :-- | :-- | :-- |
| 조사 | 하나의 조회 루프 | 비교 질문에 Deep Agents 부모, 선택적 계획과 자식 최대 1회 위임 |
| 일반 질문 | 기존 조회 루프 | 같은 경로 유지 |
| 근거와 답변 | 검증된 조회, 인용/날짜/순위 검사, 수정 1회, SSE | 외부 LangGraph 검증 유지. 자식의 요약문은 인용 근거로 사용하지 않음 |
| 데이터와 모델 | SQLite + NVIDIA + 한적 실시간 API | 같은 서비스 유지 |
| 제한 | 60초, 조회 3회, 수정 1회 | 부모와 자식이 공유. 에이전트가 늘어도 예산은 늘지 않음 |

[변경 전 README](docs/archive/guide-before-deep-agents/README.ko.md) · [도입 설계](docs/features/deep-agents/design.md) · [v1.1.0 릴리즈](https://github.com/hyunolike/hanjeok-agent/releases/tag/v1.1.0)

<br/>

## 🧭 어떤 질문에 답하나

"이번 토요일 경복궁 대신 조용한 곳 있어?"

검색창으로는 답할 수 없는 질문입니다. 장소를 찾고, 그 날짜의 혼잡 예보를 확인하고, 서비스가 그 장소에 매긴 대안 순위를 받아야 합니다. 세 가지를 차례로 해야 하고, 답을 받고 나면 질문이 하나 더 남습니다. **그걸 누가 그렇다고 했나?**

| 데이터베이스 위에 얹은 챗봇 | 한적 에이전트 |
| :-- | :-- |
| 모델이 답을 쓰고 사용자는 믿는다 | 거친 단계가 전부 화면에 있고, 단계마다 무엇을 가져왔는지 보인다 |
| 모델이 그럴듯한 것을 고른다 | 순위는 서비스가 정하고, 모델은 순서를 바꾸거나 고르지 않는다 |
| 매끄러운 답이 아무 근거 없이 나올 수 있다 | 이번 질문에서 가져온 것만 인용할 수 있고, 아니면 답을 보여 주지 않는다 |
| "데이터 없음"이 슬그머니 "괜찮을 것"이 된다 | 예보가 없는 장소는 모른다고 말하고, 한적하다고 말하지 않는다 |

<br/>

## ✨ 할 수 있는 것

<table>
  <tr>
    <td width="52%" valign="top"><img src="docs/images/guide/screens/steps.png" alt="질문을 처리하는 중인 물어보기 화면. 질문 읽기와 장소 찾기 두 단계가 끝나 있다."></td>
    <td valign="top">

### 묻고, 찾아보는 과정을 본다

- 장소와 날짜를 넣어 평소 말하듯 묻습니다.
- 질문은 **규칙으로 먼저** 읽습니다. 어느 장소인지, 어느 날짜인지, 답할 수 있는 질문인지를 여기서 정하고, 이 단계에서는 모델을 부르지 않습니다.
- 조회가 끝날 때마다 단계가 하나씩 나타납니다. 거절된 조회도 이유와 함께 보입니다.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/answer.png" alt="한적 레코드라고 적힌 인용 칩 하나가 붙은 답 카드."></td>
    <td valign="top">

### 확인할 수 있는 답을 받는다

- 인용은 두 종류입니다. 사실은 **한적 레코드**가, 한적이 그 사실을 왜 그렇게 다루는지는 **정책 문서**가 뒷받침합니다.
- 답은 보여 주기 전에 검사합니다. 이번 질문에서 가져오지 않은 것을 인용하면 통과하지 못하고, 한 번 고쳐 쓰게 한 뒤에도 실패하면 아무것도 보여 주지 않습니다.
- 요금, 운영 시간, "순위를 바꿔 줘" 같은 요청은 거절하고, 대신 무엇을 물을 수 있는지 알려 줍니다.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/path.png" alt="경로 보기. 맨 위에 경복궁, 그 아래로 순위 번호가 붙은 대안, 오른쪽에 지역, 왼쪽에 정책 문서."></td>
    <td valign="top">

### 답이 지나온 경로를 본다

- 답이 거친 장소와 연결, 문서를 그림과 목록으로 봅니다.
- 대안은 **한적이 매긴 순위 그대로** 놓입니다. 화면이 다시 정렬하지 않습니다.
- 가져온 것만 그립니다. 그림을 채우려고 더하지 않습니다.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/eval.png" alt="평가 화면. 점수 표에서 채점하지 못한 칸이 이유와 함께 채점 못 함으로 적혀 있다."></td>
    <td valign="top">

### 얼마나 잘하는지 읽는다

- 같은 질문을 두 가지 검색 방식으로 풉니다. **글 유사도만** 쓰는 방식과 **연관 링크까지** 따라가는 방식입니다.
- 점수마다 몇 문항으로 계산했는지 붙어 있습니다.
- 계산하지 못한 점수는 이유와 함께 **"채점 못 함"**으로 적습니다. 0으로 적지 않습니다.

</td>
  </tr>
</table>

질문 없이 [장소의 이웃을 둘러볼](https://agent.hanjeok.com/ko/graph?place=10000028) 수도 있습니다.

<br/>

## ⚙️ 질문 하나가 처리되는 과정

```mermaid
flowchart LR
    Q["Question"] --> S["LangGraph: scope + resolve places/dates"]
    S --> D["Decline / clarify"]
    S --> R{"2+ distinct resolved places<br/>OR 2+ distinct dates?"}
    R -->|No| L["Existing lookup loop"]
    R -->|Yes| P["Deep Agents research parent"]
    P <-->|"At most one delegation"| C["Optional evidence-researcher"]
    L --> E["Shared validated lookups + evidence ledger"]
    P --> E
    C --> E
    E --> A["LangGraph: answer + citation/date/rank gate"]
    A -->|"At most one repair"| A
    A -->|Pass| SSE["Answer + citations + path via SSE"]
```

모델은 입력을 검증하는 고정 조회 7종에서 선택합니다. 쿼리를 만들거나 서비스 순위를 바꾸거나 식별되지 않은 장소 ID를 추측할 수 없습니다. 이번 질문에서 실제로 가져온 자료만 답의 근거가 됩니다. 답변은 인용 검사를 통과한 뒤 한 번에 보내며, 고쳐 쓰기는 1회만 허용합니다.

**조사와 자식, 최종 답변/수정이 공유하는 예산:** 60초, 실패와 거절을 포함한 조회 시도 3회, 도구 호출 8회, 논리 모델 호출 6회(최종 답변과 수정용 2회 예약), 임베딩을 포함한 실제 제공자 요청 12회, 자식 위임 1회입니다. 조사 상태는 할 일 16 KiB와 전체 보존 상태 128 KiB로 제한합니다. 호스트 파일과 셸, 임의 URL, 자식의 재위임은 사용할 수 없습니다.

HTTP 기본값은 `GUIDE_RESEARCH_RUNTIME=deepagents`입니다. `langgraph`로 바꾸면 이후 요청을 기존 실행기로 처리할 수 있습니다. 실패한 질문을 다른 실행기로 자동 재시도하지 않습니다. 직접 Agent를 생성하거나 평가 러너를 호출할 때는 명시적으로 선택하지 않으면 기존 경로가 기본입니다.

## 🏗 시스템과 배포 구조

```mermaid
flowchart LR
    UI["Cloudflare Pages<br/>Next.js + vinext"] <-->|HTTPS / SSE| API["Render Free<br/>FastAPI /guide/*"]
    subgraph LG["Outer LangGraph"]
      Router["Scope + research routing"] --> Legacy["Existing lookup loop"]
      Router --> Deep["Deep Agents parent + optional child"]
      Legacy --> Gate["Answer + verification"]
      Deep --> Gate
    end
    API <--> Router
    Gate --> API
    Legacy & Deep --> Lookups["Validated fixed lookups"]
    Lookups --> DB[("Read-only SQLite<br/>places / links / wiki / vectors")]
    Lookups <-->|Forecasts / alternatives| Live["Hanjeok API"]
    Deep <-->|Native tool calls| NIM["NVIDIA Nemotron 3 Ultra"]
    Legacy & Gate <-->|Structured JSON| NIM
    Lookups <-->|1024-dimension embeddings| Embed["NVIDIA Nemotron 3.5 Embed 1B"]
```

데이터 저장소와 모델 제공자, 공개 화면은 그대로입니다. 이미지에 검증한 읽기 전용 SQLite 스냅샷을 넣고, 날짜별 예보와 대안은 한적 읽기 전용 API에서 가져옵니다. LangGraph 체크포인트는 `/tmp`의 별도 SQLite 파일에 두며 방문과 한도는 메모리에 둡니다. 공개 프로세스는 워커 1개와 동시 질문 1개로 운영합니다.

**2026-12-12 운영 배포:** API는 [hanjeok-guide.onrender.com](https://hanjeok-guide.onrender.com/guide/ready), Render Free(512 MiB), `v1.1.0` / `e4e358d`입니다. 릴리즈 워크플로가 `production`을 갱신했고, Render 자동 배포가 관찰되지 않아 기존 CLI로 검증한 SHA를 배포했습니다. 화면은 [Cloudflare Pages Free](https://agent.hanjeok.com/ko/ask)를 유지합니다. 공개 API/SSE와 CORS를 확인했으며 이번 릴리즈에서 브라우저 UI 검사를 다시 수행하지는 않았습니다.

[Deployment](docs/deploy.md) · [512 MiB / snapshot](deployment/guide-free/README.md) · [SQLite implementation](bench/src/guide/sqlite_store.py)

## 📊 검증 결과와 남은 품질 문제

2026-12-12 기준입니다. 아래 검사는 서로 다른 실행이며 점수를 합산하지 않습니다.

| 검사 | 확인한 결과 |
| :-- | :-- |
| 오프라인 / CI | 백엔드 592개 통과, 통합/실제 제공자 검사 43개 제외. CI 작업 4개 통과. |
| 512 MiB 수용 검사 | 네이티브 amd64, 스왑 0에서 일반 질문 50회 반복과 합성 SDK 부모/자식 실행. 커널 최대 203.19 MiB, OOM 없음. 가짜 제공자와 별도 데이터 fixture를 썼으며 Render 메모리나 동시 부하 측정값은 아님. |
| 실제 제공자 최초 60문항 | 답변 37, 거절 12, 실패 11. 기대 출처와 경고 유무를 엄격히 검사한 성공은 **37/60**. 예상된 범위 밖 거절 10개 포함. SDK 조사는 날짜 비교 10문항에서만 선택됨. |
| 인용 검증 수정 후 별도 날짜 재실행 | **10/10**에서 기대 날짜 출처 2개를 모두 인용하고 경고 없이 답변. 최장 54.971초. 최초 60문항 결과를 대체하지 않음. |
| 배포 후 공개 API | **3/3**: 두 장소 20.912초, 두 날짜 14.503초, 일반 예보 8.508초. 출처 ID와 인용, terminal done 1개, Ultra 모델 확인. 개별 관측값이며 지연 시간 벤치마크는 아님. |
| 유지된 스냅샷 | 2026-11-23 export: 장소 12,106 / 관계 43,087 / 행사 209 / 지역 229. 위키 `7fc19c0`, 18문서 / 83청크. |

**전체 품질 기준을 통과한 상태는 아닙니다.** 최초 실행에는 정책과 관련 장소 질문의 기대 출처 누락, 제공자 오류가 남아 있습니다. 당시 `multi_place`로 분류된 문항도 대부분 기준 장소 하나와 지역만 언급해 기존 경로를 탔습니다. 별도 날짜 재실행과 공개 3건만으로 전반적인 품질 향상을 주장하지 않습니다.

[Release / verification](docs/features/deep-agents/reviews/2026-12-12-release.md) · [60 questions](docs/features/deep-agents/reviews/2026-12-12-provider-60-before-colon.json) · [Date rerun](docs/features/deep-agents/reviews/2026-12-12-provider-dates-final.json) · [Public API](docs/features/deep-agents/reviews/2026-12-12-production.json) · [Memory](docs/features/deep-agents/reviews/2026-12-12-ci-memory.json)

## 🛠 기술 스택

| 영역 | 현재 구성 |
| :-- | :-- |
| 에이전트 | Python 3.13, FastAPI, 외부 LangGraph + LangChain, **Deep Agents 0.7.46** |
| 데이터/검색 | 읽기 전용 SQLite, sqlite-vec 정확 코사인 검색, 고정 SQL, 한적 실시간 API |
| 모델 | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b`: 조사에 native tool call, 최종 답변과 기존 경로에 구조화 JSON |
| 임베딩 | NVIDIA `nvidia/nemotron-3.5-embed-1b`, 1024차원, HTTP |
| 화면/배포 | Next.js 16, React 19, Tailwind 4, vinext. Cloudflare Pages Free + Render Free |
| 별도 도구 | Neo4j 어댑터와 MCP CLI 유지. 운영자 평가/RAGAS는 공개 API 밖에서 실행. Langfuse 선택 사용 |

<br/>

## 🗂 저장소 둘러보기

| 경로 | 무엇인가 |
| :-- | :-- |
| [`bench/src/guide/`](bench/src/guide/) | 에이전트 본체. 범위 규칙, 조회, LangGraph 루프, 인용 검증, API, MCP 서버, 평가 |
| [`bench/tests/`](bench/tests/) | 단위, 계약, Neo4j 통합 테스트와 지어낸 장소로 만든 가상 내보내기 파일 |
| [`bench/Dockerfile.api`](bench/Dockerfile.api) · [`bench/deploy/`](bench/deploy/) | 현재 읽기 전용 SQLite API 이미지와 운영자 데이터 준비/검증 도구. 기존 `bench/Dockerfile`은 Neo4j 동거 구성으로 보존 |
| [`frontend/`](frontend/) | 화면 네 개와, 움직이는 구조도로 에이전트를 소개하는 홈 |
| [`specs/002-hanjeok-guide-agent/`](specs/002-hanjeok-guide-agent/) | 명세, 조사한 결정, 데이터 모델, 계약, 작업 목록 |
| [`docs/prd/`](docs/prd/hanjeok-guide-agent.md) | 제품 요구사항 |
| [`docs/deploy.md`](docs/deploy.md) | 현재 Render/Cloudflare 배포와 이전 배포 기록 링크 |
| [`server/`](server/) | 앞서 만든 코스 설명기 (Kotlin, Spring AI). 아래 참고 |

### 핵심 생각을 코드에서 읽을 곳

- [`scope.py`](bench/src/guide/scope.py): 모델을 부르기 전에 질문에 대해 정하는 것
- [`lookups.py`](bench/src/guide/lookups.py): 조회 일곱 가지와 각각이 거절하는 것
- [`agent.py`](bench/src/guide/agent.py): LangGraph 루프, 멈췄다 이어 가기, 예산
- [`deep_research.py`](bench/src/guide/deep_research.py), [`research_budget.py`](bench/src/guide/research_budget.py), [`research_claims.py`](bench/src/guide/research_claims.py) — 조사 부모/자식, 공유 예산, 근거 주장 검사
- [`citations.py`](bench/src/guide/citations.py): 인용 검증
- [`export.py`](bench/src/guide/export.py): 목록 파일과 다른 내보내기 파일을 거절하기
- [`forbidden.py`](bench/src/guide/forbidden.py): 규칙으로 세는 금지 행동 여덟 가지

<br/>

## 🚀 로컬에서 실행하기

화면만 띄워 녹화한 응답을 재생합니다. Node 22와 pnpm이 필요합니다.

```bash
cd frontend
pnpm install
pnpm dev          # http://localhost:3000/ko/ask
```

현재 배포와 같은 SQLite API는 저장소 루트에서 아래처럼 실행합니다. 먼저 [환경 변수 예시](deployment/guide-free/env.example)를 저장소 밖에 복사해 NVIDIA 키와 로컬 CORS 오리진을 설정합니다.

```bash
docker build -f bench/Dockerfile.api -t hanjeok-guide:api bench
docker run --rm --memory 512m --memory-swap 512m --cpus 1 \
  --env-file /path/outside-repository/guide.env -e GUIDE_STORE=sqlite \
  -p 127.0.0.1:8090:8000 hanjeok-guide:api
```

기존 Neo4j 어댑터를 가상 데이터로 실행하는 방법도 유지합니다. Python 3.13, uv, Docker가 필요합니다.

```bash
cd bench
docker compose up -d
uv sync
uv run guide refresh --export tests/fixtures/hanjeok-export
GUIDE_LIVE_MODE=replay uv run uvicorn guide.api:app --port 8090   # 답을 받으려면 NVIDIA_API_KEY 필요

uv run pytest                    # offline tests
uv run guide mcp                 # 같은 에이전트를 MCP로 (stdio)
```

화면을 서비스에 연결하려면 `NEXT_PUBLIC_GUIDE_BASE_URL=http://localhost:8090 pnpm dev`로 띄웁니다.

<br/>

## ⚠️ 알려진 한계와 그림 출처

- 무료 인스턴스는 유휴 상태에서 잠들 수 있습니다. 콜드 스타트는 다시 측정하지 않았으며 제공자 오류와 공유 키의 호출 한도 때문에 질문이 실패할 수 있습니다.
- 두 글자 지명은 보수적으로 매칭합니다. 근거나 문장이 모호하면 답변을 보류할 수 있습니다.
- 방문과 한도는 프로세스 재시작 시 초기화됩니다. 장기 개인 기억이 아니며 현재 인스턴스는 하나입니다.
- 새 비교 그림은 기존 잎새 캐릭터와 로고를 참고해 AI로 생성했습니다. 별도 SVG 범례에는 원본 마크를 유지했습니다. [프롬프트와 출처 기록](design/readme-deep-agents/v1/provenance.json). LangChain 로고는 [공식 브랜드 자료](https://www.langchain.com/brand-assets), 나머지 아이콘은 [Simple Icons](https://simpleicons.org)(CC0)를 사용했습니다.
- 기존 그림 기록: [캐릭터](design/guide-character/v1/provenance.json), [홈](design/home-intro/v1/), [흐름도](design/agent-flow/v1/).

## 📚 README 이전 이력

- [Deep Agents 도입 전: SQLite / NVIDIA 조회 루프](docs/archive/guide-before-deep-agents/README.ko.md) — `de4621d` 기준 보관본과 [해당 커밋의 원문](https://github.com/hyunolike/hanjeok-agent/blob/de4621df17029a7aa1d171f712ca3b968108673f/README.ko.md).
- [더 이전 Cloud Run / Neo4j 구조](docs/archive/guide-before-sqlite/README.ko.md).
- [최초 Kotlin / Spring AI 코스 설명기](docs/explainer/README.ko.md).
- [README 전체 커밋 이력](https://github.com/hyunolike/hanjeok-agent/commits/main/README.ko.md).

<br/>

## 👤 만든 사람

<div align="center">

| <img src="https://github.com/hyunolike.png" width="120" height="120"> |
| :---: |
| [hyunolike](https://github.com/hyunolike) |

</div>

2026년 오픈소스 AI 자동화 에이전트 풀스택 과정의 프로젝트로 만들었습니다. 남은 일은 [이슈](https://github.com/hyunolike/hanjeok-agent/issues)에서 관리합니다.

## 📄 라이선스

[MIT](LICENSE) — © 2026 hyunolike.
