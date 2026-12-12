# 현재 배포 구조

2026-12-12 `v1.1.0` 실제 배포와 검증 기록 기준이다. 공개 안내 API는 **Render Free + 읽기 전용
SQLite**, 화면은 **Cloudflare Pages Free**로 운영한다. 기존 Cloud Run·Neo4j 동거
구성과 Vercel 배포 명령은 [이전 배포 안내](archive/guide-before-sqlite/deploy.md)에 보존했다.
Deep Agents 도입 전 배포 설명은 [SQLite 초기 배포 기록](archive/guide-before-deep-agents/deploy.md),
당시 README는 [한국어](archive/guide-before-deep-agents/README.ko.md)와
[English](archive/guide-before-deep-agents/README.md)로 볼 수 있다.

## 배포 위치와 연결

```mermaid
flowchart LR
    Browser["Browser"] <-->|"HTML / JS / CSS"| Pages["Cloudflare Pages Free"]
    Browser <-->|"HTTPS + SSE"| API["Render Free: FastAPI"]
    API --> Snapshot[("Image: read-only SQLite")]
    API --> State[("/tmp: checkpoints")]
    API <-->|"Answer / query embedding"| NVIDIA["NVIDIA HTTP APIs"]
    API <-->|"Forecast / alternatives"| Hanjeok["Hanjeok read-only API"]
```

| 항목 | 배포된 값 |
| --- | --- |
| 공개 화면 | [agent.hanjeok.com/ko/ask](https://agent.hanjeok.com/ko/ask) |
| 프론트 프로젝트 | Cloudflare Pages `hanjeok-agent`, Production `main` |
| 안내 API | `https://hanjeok-guide.onrender.com` |
| Render 서비스 | `hanjeok-guide`, `srv-dc2epkrrjlhs73cgqp5g`, Free, Singapore |
| 소스 | `production` 브랜치, `v1.1.0` / `e4e358db26d1623f6a7ebc23a7339766e0e81827` |
| 이미지 정의 | [`bench/Dockerfile.api`](../bench/Dockerfile.api), context `bench/` |
| 공개 프로필 | [`deployment/guide-free/render.yaml`](../deployment/guide-free/render.yaml), `GUIDE_STORE=sqlite` |
| 프론트 패키징 | Next.js 16 + vinext → ESM Pages Worker와 정적 자산 |
| 상태 | uvicorn 워커1, 동시 질문1, 방문/한도는 메모리, 체크포인트는 `/tmp` |

화면을 내려주는 Pages와 질문을 받는 Render는 별도 서비스다. 브라우저가 Render의
`/guide/*`에 직접 접근하고 SSE로 조회 단계와 최종 답변을 받는다. API CORS는
`https://agent.hanjeok.com`을 허용한다. `pages.dev` 주소를 추가로 쓰려면 허용 오리진을
명시적으로 추가해야 한다.

## 이미지에 들어가는 것

공개 관광 export와 고정 위키, 검증한 동일 공간의 벡터를 운영자 작업으로 SQLite에
묶는다. 배포 시점 자료는 장소12,106개, 관계43,087개, 행사209개와 위키18문서/83청크다.
`bench/data/manifest.json`이 export와 위키 revision, 벡터 식별자, 건수, 압축/원본 해시를 묶는다.

Docker 빌드는 manifest가 가리키는 압축 파일의 해시를 확인하고 DB를 해제한다.
API 시작 시 원본 해시와 스키마, 건수, 두 코퍼스 벡터 식별자를 검사하고 읽기 전용으로 연다.
공개 컨테이너에 Neo4j 서버나 로컬 모델 가중치를 넣지 않는다. API는 질의 임베딩과
구조화 답변을 NVIDIA로 요청하고, 날짜별 예보와 대안만 한적 API에서 실시간 조회한다.
조사 경로는 같은 NVIDIA 모델의 native tool call을 사용한다. HTTP 기본값인
`GUIDE_RESEARCH_RUNTIME=deepagents`는 서로 다른 식별 장소 2개 이상 또는 날짜 2개 이상의
질문에만 적용한다. 일반 질문은 기존 실행기를 유지한다. `langgraph`로 바꾸면 이후 요청은
기존 경로를 사용하며 실패한 질문을 자동으로 다른 실행기로 재실행하지 않는다.

데이터 갱신은 새 파일을 만들어 재배포한다. 실행 중인 DB의 핫스왑이나 방문 상태의
영구 보존은 지원하지 않는다. 생성 명령과 캐시/위키 검증 조건은
[512MiB 프로필 문서](../deployment/guide-free/README.md)에 있다.

## 배포 순서

1. 작업 브랜치에 코드와 검증한 SQLite gzip/manifest를 커밋하고 PR로 `main`에 머지한다.
   커밋 제목은 Conventional Commits(`feat:`, `fix:`, `docs:` …)를 따른다 — 버전과
   변경 기록이 거기서 나온다.
2. `main`의 `build`가 통과하면 `release` 워크플로가 릴리즈 PR(`chore(main): release x.y.z`)을
   만들거나 고친다. `main`에 머지하는 것만으로는 배포되지 않는다.
   `v1.1.0`에서는 Actions의 PR 생성 권한 제한으로 이 단계가 실패했다. 생성된 브랜치는
   그대로 두고 운영자가 PR #38을 열어 pending release 라벨과 함께 병합했다.
3. 릴리즈 PR을 머지하면 `build`가 한 번 더 돌고, 통과하면 태그 `vX.Y.Z`와 GitHub Release가
   생기고 `production` 브랜치가 그 커밋으로 옮겨진다. Render는 `production` 자동 배포로 설정돼
   있으나, 이번에는 갱신 후 약 100초 동안 새 배포가 관찰되지 않아 같은 검증 SHA를 CLI로
   배포했다. 자동 시작이 없었던 원인은 확인하지 못했다.
   되돌릴 때는 `git push --force origin vX.Y.Z:production`(이전 태그)이다.
4. API의 ready/status와 실제 SSE 질문, 원본 인용 및 CORS를 확인한다.
5. 새 API 주소를 프론트 환경 변수에 넣고 다시 빌드한 뒤 Pages 운영 환경에 배포한다.
6. 공개 사용자 도메인에서 질문과 최종 답변이 실제로 보이는지 확인한다.

### Render

필요한 시크릿은 기존 `NVIDIA_API_KEY`다. 값은 Render 시크릿/환경 변수로 주입하고
Git, Docker build argument나 프론트 환경 변수에 넣지 않는다. SQLite 프로필은 Aura 접속값을
요구하지 않는다. NVIDIA 무료 접근은 프로토타이핑 범위이며 상시 가용성을 보장하지 않는다.

환경 변수 예시와 조회/방문 한도는 [env.example](../deployment/guide-free/env.example)에 있다.
검증한 커밋을 기존 서비스에 배포할 때는 다음과 같이 실행할 수 있다.

```bash
render blueprints validate deployment/guide-free/render.yaml --output json --confirm
# 배포 확인된 커밋. 새 버전은 검증한 SHA로 바꾼다.
render deploys create srv-dc2epkrrjlhs73cgqp5g \
  --commit e4e358db26d1623f6a7ebc23a7339766e0e81827 --wait

curl -fsS https://hanjeok-guide.onrender.com/guide/ready
curl -fsS https://hanjeok-guide.onrender.com/guide/status
curl -sN https://hanjeok-guide.onrender.com/guide/ask \
  -H 'content-type: application/json' \
  -d '{"question":"혼잡 등급은 어떤 기준으로 나눠?","strategy":"graph"}'
```

`/guide/ready`는 데이터 준비 상태만 확인한다. NVIDIA나 한적 API까지 성공했다는 뜻은
아니므로 실제 질문에서 `answer`, 근거 레코드와 terminal `done`을 확인한다. 실패 보고서를
정상 완료로 집계하지 않는다.

### Cloudflare Pages

`frontend/.env.production.local`의 안내 API 주소는 아래 값이다. 브라우저에 포함되는
공개 주소이며 시크릿이 아니다. Kotlin 코스 설명기의 `NEXT_PUBLIC_AGENT_BASE_URL`은
별도이며 이번 Python API 이전으로 복구된 것은 아니다.

```dotenv
NEXT_PUBLIC_GUIDE_BASE_URL=https://hanjeok-guide.onrender.com
```

```bash
cd frontend
pnpm install --frozen-lockfile
pnpm test
pnpm build:pages
pnpm deploy:pages --branch main
```

`build:pages`는 `scripts/prepare-pages.mjs`로 단일 ESM `_worker.js`와 정적 자산을 만든다.
Wrangler는 [`deployment/cloudflare-pages/wrangler.jsonc`](../deployment/cloudflare-pages/wrangler.jsonc)를
사용한다. `--branch main`은 Pages 운영 환경을 선택하는 라벨로, Git main에 병합하는 명령이 아니다.
`NEXT_PUBLIC_*` 값은 빌드에 포함되므로 주소 변경 후 재빌드가 필요하다.

## 실제 확인과 남은 한계

[릴리즈 기록](features/deep-agents/reviews/2026-12-12-release.md)에 CI, 태그와 production 갱신,
CLI 대체 배포를 남겼다. Render `dep-dcekinavcj2c73cidpig`는 2026-12-12 13:18:48 UTC에 live가 됐다.
[공개 API 확인](features/deep-agents/reviews/2026-12-12-production.json)에서 ready/status200,
두 장소 비교 20.912초, 두 날짜 비교 14.503초, 일반 예보 8.508초를 확인했다.
세 질문 모두 실제 NVIDIA 모델과 근거 레코드/인용, terminal done 1개, 프론트 CORS가 정상이다.
개별 관측값이며 지연 시간 벤치마크가 아니다. 이번에는 프론트를 다시 배포하거나 브라우저 UI 검사를
재실행하지 않았다. 이전 화면 검증은 [SQLite 초기 배포 기록](archive/guide-before-deep-agents/deploy.md)에 있다.

오프라인 테스트는 백엔드592개 통과/43개 제외, CI 작업4개 통과다.
[네이티브 amd64 512MiB/스왑0 검사](features/deep-agents/reviews/2026-12-12-ci-memory.json)는
일반 질문50회와 합성 SDK 부모/자식 실행에서 커널 최대203.19MiB, OOM0을 기록했다.
가짜 제공자와 별도 데이터 fixture를 썼으며 Render 자체 메모리나 동시 부하 측정값이 아니다.

[최초 실제 제공자60문항](features/deep-agents/reviews/2026-12-12-provider-60-before-colon.json)은
답변37/거절12/실패11이며 기대 출처와 경고를 엄격히 검사한 성공은37/60이다.
예상된 범위 밖 거절10개를 포함하며, SDK 조사 경로는 날짜 비교10문항에서만 선택됐다.
인용 검증의 날짜 주제어 오탐을 수정한 뒤 [별도 날짜10문항](features/deep-agents/reviews/2026-12-12-provider-dates-final.json)은
모두 기대 날짜 출처2개를 인용하고 경고 없이 답변했다. 이 결과로 최초 점수를 대체하지 않는다.
정책/관련 장소 출처 누락과 제공자 오류가 남아 있어 전체 품질 통과를 주장하지 않는다.
무료 인스턴스의 절전과 모델 제공자의 호출 한도도 적용된다.

## 서버 연결을 기다리는 화면

질문 화면은 진입 시 `/guide/ready`로 API를 깨운다. 사용자는 준비되는 동안 질문을
작성하거나 잎새의 사용 팁 카드를 넘길 수 있다. 실서버 예시 질문은 입력창만 채우고
자동 전송하지 않는다. 제출한 질문은 준비 완료 뒤 한 번만 보내며, 연결 재시도와
취소 시 질문을 보존한다. 준비 확인 90초와 답변 스트림 90초는 별도 예산이다.

카드 조작은 연결 후에도 유지해 키보드 포커스를 보존한다. `/guide/ready` 성공은
데이터 준비이며 원격 모델의 응답 성공까지 보장하지 않는다.
[명세와 검증 기록](features/guide-warmup/tasks.md)에 테스트와 공개 배포 결과를 기록한다.

## 이전 구조와 기록

- [Deep Agents 도입 전 배포 설명](archive/guide-before-deep-agents/deploy.md)과
  [README](archive/guide-before-deep-agents/README.ko.md): SQLite 초기 배포와 당시 측정값.
- [이전 배포 안내 전체](archive/guide-before-sqlite/deploy.md): Cloud Run/Vercel 명령,
  Kotlin 설정, 프론트의 첫 Cloudflare 이전과 당시 중단 상태.
- [이전 한국어 README](archive/guide-before-sqlite/README.ko.md): Neo4j와 로컬 임베딩을
  함께 띄우던 시스템 그림, 과거 데이터/평가 표.
- [코스 설명기](explainer/README.ko.md): Kotlin/Spring AI 컴포넌트의 설계와 실험.

기존 이미지와 소스, 평가 기록은 삭제하지 않는다. 현재 프로필로 이전 구조의 메모리나
응답 시간, 품질 점수를 보증하지 않는다.
