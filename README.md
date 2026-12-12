<div align="center">

<a href="https://agent.hanjeok.com"><img src="docs/media/hanjeok-guide.jpg" alt="Hanjeok Agent — a green leaf scout holding a card, above the name and the address agent.hanjeok.com" width="820"></a>

# Hanjeok Agent

**Ask where it's crowded. See where the answer came from.**

A travel guide agent for the [Hanjeok](https://hanjeok.com) service. It looks things up in steps you can watch,<br/>
and answers citing only what it fetched for your question.

**English** · [한국어](./README.ko.md) · [日本語](./README.ja.md) · [中文](./README.zh.md)

[![Live demo](https://img.shields.io/badge/Live_demo-agent.hanjeok.com-172033?style=for-the-badge&logo=googlechrome&logoColor=white)](https://agent.hanjeok.com/en/ask)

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

<a href="docs/media/hanjeok-guide.mp4"><img src="docs/media/hanjeok-guide.gif" alt="A question is asked on the live site. Steps appear one by one, then an answer with a citation chip, then the path of ranked alternatives, then the evaluation table." width="760"></a>

<sub>A 20-second recording from the previous deployment. Current architecture and verification are documented below.</sub>

</div>

<br/>

## 🆕 What changed in v1.1.0

**LangGraph stays in charge. Deep Agents adds bounded research for comparisons.** A question with at least two distinct resolved places or two distinct dates takes the new path; simpler questions keep the existing lookup loop.

<p align="center"><img src="docs/images/guide/deep-agents-evolution.png" alt="Cute 3D leaf scouts compare the former LangGraph lookup loop with a Deep Agents research parent and optional child inside LangGraph. Both share SQLite, NVIDIA, evidence verification and SSE." width="1000"></p>

<p align="center"><img src="docs/images/guide/tech-logos.svg" alt="Deep Agents, LangGraph, FastAPI, NVIDIA, SQLite, Python, Next.js" width="1000"></p>

| Part | Before | Now |
| :-- | :-- | :-- |
| Research | One lookup loop | Deep Agents parent, optional planning and at most one child for comparison questions |
| Ordinary questions | Existing lookup loop | Same path |
| Evidence and answers | Validated lookups, citation/date/rank checks, one repair, SSE | Same outer LangGraph checks; child prose is never citation evidence |
| Data and model | SQLite + NVIDIA + live Hanjeok API | Same services |
| Limits | 60 seconds, 3 lookups, one repair | Shared across parent/child; no extra allowance per agent |

[README before this change](docs/archive/guide-before-deep-agents/README.md) · [Design](docs/features/deep-agents/design.md) · [v1.1.0 release](https://github.com/hyunolike/hanjeok-agent/releases/tag/v1.1.0)

<br/>

## 🧭 The question this answers

"Somewhere quiet instead of Gyeongbokgung this Saturday?"

A search box cannot answer that. It takes three things in a row: find the place, check how crowded it is forecast to be on that date, then ask which alternatives the service ranks for it. And once an answer comes back, a second question follows: **who says so?**

| A chat box over a database | Hanjeok Agent |
| :-- | :-- |
| The model writes an answer and you take its word | Every step it took is on screen, with what each one fetched |
| The model picks what sounds good | The service ranks; the model never reorders or chooses |
| A fluent answer may rest on nothing | An answer may cite only what this question fetched, or it is not shown |
| "No data" quietly becomes "probably fine" | A place with no forecast is reported as unknown, never as quiet |

<br/>

## ✨ What you can do

<table>
  <tr>
    <td width="52%" valign="top"><img src="docs/images/guide/screens/steps.png" alt="The ask screen while a question is being worked on: two finished steps, reading the question and finding the place."></td>
    <td valign="top">

### Ask, and watch it work

- Ask in your own words, with a place and a date.
- The question is read **by rule first**: which place, which date, and whether it is something the agent answers at all. No model is called for that.
- Each lookup appears as it finishes. A lookup that was refused is shown too, with the reason.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/answer.png" alt="An answer card with one citation chip labelled Hanjeok record."></td>
    <td valign="top">

### Get an answer you can check

- Citations come in two kinds: a **Hanjeok record** for a fact, a **policy document** for why the service treats it that way.
- An answer is checked before it is shown. Citing something that was not fetched for this question fails the check; after one repair attempt, nothing is shown.
- Prices, opening hours and "reorder the ranking for me" are declined, with a sentence saying what can be asked instead.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/path.png" alt="The path view: Gyeongbokgung at the top, alternatives numbered in rank order below it, regions on the right, policy documents on the left."></td>
    <td valign="top">

### See the path it took

- The places, links and documents the answer touched, as a drawing and as a list.
- Alternatives are **in the order Hanjeok ranked them**. The screen does not re-sort.
- It shows exactly what was fetched. Nothing is added to make the picture fuller.

</td>
  </tr>
  <tr>
    <td valign="top"><img src="docs/images/guide/screens/eval.png" alt="The evaluation page: a scores table where unscored cells say Not scored with a reason."></td>
    <td valign="top">

### Read how well it does

- Two retrieval strategies answer the same questions: **text similarity only**, and **plus relatedness links**.
- Every score carries the number of questions behind it.
- A score that could not be computed says **"Not scored"** and why. It is never a zero.

</td>
  </tr>
</table>

Also: [browse a place's neighbours](https://agent.hanjeok.com/en/graph?place=10000028) without asking anything.

<br/>

## ⚙️ How one question is handled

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

The model chooses from seven fixed, validated lookups. It cannot write queries, reorder service rankings, or guess unresolved place IDs. Only evidence fetched for this question may support an answer. The answer is emitted whole after verification; one repair is allowed.

**One budget shared by research, its child and final answer/repair:** 60 seconds, 3 lookup attempts (including failed/refused ones), 8 tool calls, 6 logical model calls (2 reserved for final answer/repair), 12 physical provider attempts including embeddings, and one child delegation. Research state is bounded to 16 KiB of todos and 128 KiB aggregate retained state. Host files, shell, arbitrary URLs and child redelegation are unavailable.

HTTP requests default to `GUIDE_RESEARCH_RUNTIME=deepagents`. Set it to `langgraph` to route later requests through the existing executor. Failure does not automatically rerun a question through the other runtime. Direct Agent/evaluation callers keep the legacy default unless explicitly configured.

## 🏗 System and deployment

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

The data backend, provider and public screens are unchanged. The image contains a verified, read-only SQLite snapshot; forecasts and dated alternatives come from Hanjeok’s read-only API. A separate SQLite file in `/tmp` stores LangGraph checkpoints; visits and limits are held in memory. The public process has one worker and accepts one concurrent question.

**Deployed on 2026-12-12:** API [hanjeok-guide.onrender.com](https://hanjeok-guide.onrender.com/guide/ready), Render Free (512 MiB), release `v1.1.0` / `e4e358d`. The release workflow updated `production`; after no automatic Render deployment was observed, the verified SHA was deployed with the existing CLI. Screens remain on [Cloudflare Pages Free](https://agent.hanjeok.com/en/ask). Public API/SSE and CORS were checked; this release did not repeat browser UI testing.

[Deployment](docs/deploy.md) · [512 MiB / snapshot](deployment/guide-free/README.md) · [SQLite implementation](bench/src/guide/sqlite_store.py)

## 📊 Verification and remaining quality gaps

These are separate checks, not one combined quality score (2026-12-12).

| Check | Observed result |
| :-- | :-- |
| Offline / CI | 592 backend tests passed, 43 integration/real-provider checks deselected; four CI jobs passed. |
| 512 MiB acceptance | Native amd64, zero swap, 50 repeated ordinary questions plus synthetic SDK parent/child: kernel peak 203.19 MiB, no OOM. Fake provider and separate data fixture; not Render memory or concurrency measurement. |
| Original real-provider set, 60 questions | 37 answered, 12 declined, 11 failed; strict expected-source / warning-free success **37/60**. Includes 10 expected unsupported declines. Only 10 date comparisons selected SDK research. |
| Separate date rerun after citation fix | **10/10** answered with both expected dated sources and no warnings; slowest 54.971 s. Does not replace the original 60-question result. |
| Public API after deployment | **3/3**: two places (20.912 s), two dates (14.503 s), ordinary forecast (8.508 s). Source IDs, citations, one terminal done and Ultra model checked. Individual observations, not latency benchmarks. |
| Unchanged snapshot | 2026-11-23 export: 12,106 places / 43,087 links / 209 events / 229 regions; wiki `7fc19c0`, 18 documents / 83 chunks. |

**The full quality gate has not passed.** Policy and related-place source coverage and provider failures remain in the original run. Most questions labelled `multi_place` there mention only one base place plus a region and took the legacy route. The separate date rerun and three public checks do not establish general quality improvement.

[Release / verification](docs/features/deep-agents/reviews/2026-12-12-release.md) · [60 questions](docs/features/deep-agents/reviews/2026-12-12-provider-60-before-colon.json) · [Date rerun](docs/features/deep-agents/reviews/2026-12-12-provider-dates-final.json) · [Public API](docs/features/deep-agents/reviews/2026-12-12-production.json) · [Memory](docs/features/deep-agents/reviews/2026-12-12-ci-memory.json)

## 🛠 Tech stack

| Area | Current configuration |
| :-- | :-- |
| Agent | Python 3.13, FastAPI, outer LangGraph + LangChain, **Deep Agents 0.7.46** |
| Data/search | Read-only SQLite, sqlite-vec exact cosine search, fixed SQL; live Hanjeok API |
| Model | NVIDIA `nvidia/nemotron-3-ultra-550b-a55b`: native tools for research, structured JSON for final answers and legacy path |
| Embedding | NVIDIA `nvidia/nemotron-3.5-embed-1b`, 1024 dimensions, HTTP |
| Screens / hosting | Next.js 16, React 19, Tailwind 4, vinext; Cloudflare Pages Free + Render Free |
| Other tools | Neo4j adapter and MCP CLI retained; operator evaluation/RAGAS outside public API; optional Langfuse |

<br/>

## 🗂 Repository tour

| Path | What it is |
| :-- | :-- |
| [`bench/src/guide/`](bench/src/guide/) | The agent: scope rules, lookups, LangGraph loop, citation gate, API, MCP server, evaluation |
| [`bench/tests/`](bench/tests/) | Unit, contract and Neo4j integration tests; a synthetic export of invented places |
| [`bench/Dockerfile.api`](bench/Dockerfile.api) · [`bench/deploy/`](bench/deploy/) | Current read-only SQLite API image and operator preparation/checking tools; `bench/Dockerfile` retains the legacy Neo4j co-located image |
| [`frontend/`](frontend/) | The four screens, plus a home page that introduces the guide with an animated architecture diagram |
| [`specs/002-hanjeok-guide-agent/`](specs/002-hanjeok-guide-agent/) | Specification, research decisions, data model, contracts, tasks |
| [`docs/prd/`](docs/prd/hanjeok-guide-agent.md) | Product requirements (Korean) |
| [`docs/deploy.md`](docs/deploy.md) | Current Render/Cloudflare deployment and links to previous deployment records |
| [`server/`](server/) | The earlier course explainer (Kotlin, Spring AI) — see below |

### Where to read the core ideas in code

- [`scope.py`](bench/src/guide/scope.py) — what is decided about a question before any model is asked
- [`lookups.py`](bench/src/guide/lookups.py) — the seven lookups and what each refuses
- [`agent.py`](bench/src/guide/agent.py) — the LangGraph loop, the pause, the budgets
- [`deep_research.py`](bench/src/guide/deep_research.py), [`research_budget.py`](bench/src/guide/research_budget.py), [`research_claims.py`](bench/src/guide/research_claims.py) — bounded research parent/child; shared budgets; evidence claim checks
- [`citations.py`](bench/src/guide/citations.py) — the gate
- [`export.py`](bench/src/guide/export.py) — refusing an export that is not what its manifest says
- [`forbidden.py`](bench/src/guide/forbidden.py) — eight behaviours counted by rule

<br/>

## 🚀 Run it locally

Screens only, replaying recorded responses. Needs Node 22 and pnpm.

```bash
cd frontend
pnpm install
pnpm dev          # http://localhost:3000/en/ask
```

Run the deployed SQLite profile from the repository root. First copy the [environment template](deployment/guide-free/env.example) outside the repository and configure the NVIDIA key and local CORS origin.

```bash
docker build -f bench/Dockerfile.api -t hanjeok-guide:api bench
docker run --rm --memory 512m --memory-swap 512m --cpus 1 \
  --env-file /path/outside-repository/guide.env -e GUIDE_STORE=sqlite \
  -p 127.0.0.1:8090:8000 hanjeok-guide:api
```

The legacy Neo4j adapter can still run on the synthetic export. It needs Python 3.13, uv and Docker.

```bash
cd bench
docker compose up -d
uv sync
uv run guide refresh --export tests/fixtures/hanjeok-export
GUIDE_LIVE_MODE=replay uv run uvicorn guide.api:app --port 8090   # NVIDIA_API_KEY needed to answer

uv run pytest                    # offline tests
uv run guide mcp                 # the same agent over MCP (stdio)
```

Then point the screens at it: `NEXT_PUBLIC_GUIDE_BASE_URL=http://localhost:8090 pnpm dev`.

<br/>

## ⚠️ Known limits and illustration credits

- Free instances may sleep; cold-start latency was not remeasured. Provider errors and shared-key rate limits can still fail a request.
- Two-character place names are matched conservatively. Ambiguous evidence or prose can cause an answer to be withheld.
- Visits and limits reset with the process; this is not durable personal memory. The service currently uses one instance.
- The new comparison is AI-generated from the existing leaf scout and logo references. The separate SVG legend preserves the source marks. [Prompt, sources and provenance](design/readme-deep-agents/v1/provenance.json). LangChain marks: [brand assets](https://www.langchain.com/brand-assets); other icons: [Simple Icons](https://simpleicons.org) (CC0).
- Earlier character/illustration records: [character](design/guide-character/v1/provenance.json), [home](design/home-intro/v1/), [flow](design/agent-flow/v1/).

## 📚 README history

- [Before Deep Agents: SQLite / NVIDIA lookup loop](docs/archive/guide-before-deep-agents/README.md) — preserved from `de4621d`, with an [immutable Git version](https://github.com/hyunolike/hanjeok-agent/blob/de4621df17029a7aa1d171f712ca3b968108673f/README.md).
- [Earlier Cloud Run / Neo4j architecture](docs/archive/guide-before-sqlite/README.md).
- [Original Kotlin / Spring AI course explainer](docs/explainer/README.md).
- [All README commits](https://github.com/hyunolike/hanjeok-agent/commits/main/README.md).

<br/>

## 👤 Author

<div align="center">

| <img src="https://github.com/hyunolike.png" width="120" height="120"> |
| :---: |
| [hyunolike](https://github.com/hyunolike) |

</div>

Built as the project for a full-stack open-source AI agent course (2026). Open follow-ups are tracked in [issues](https://github.com/hyunolike/hanjeok-agent/issues).

## 📄 License

[MIT](LICENSE) — © 2026 hyunolike.
