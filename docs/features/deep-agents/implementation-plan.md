# Hanjeok Deep Agents Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans in this session.
> The user approved implementation; do not repeat design approval. Use fresh
> independent preparation and final reviews. The original local-only scope was
> extended by the user's 2026-12-12 follow-up to provider checks, commit and deployment.

**Goal:** Run bounded multi-place/date evidence research through Deep Agents.
**Architecture:** Preserve the outer LangGraph, shared Lookups ledger and final
answer/verify nodes. A native-tool model adapter and a request-owned budget serve
a real Deep Agents parent and one optional evidence child.
**Tech Stack:** Python 3.13, deepagents 0.7.46, LangChain, LangGraph, existing NVIDIA API.
**Spec:** [approved design](design.md), [requirements](spec.md).

## Global Constraints

- Base: origin/main 6f15dab; current feature branch feat/guide-deepagents.
- Three lookup attempts, eight tools, six logical model calls, twelve provider
  attempts, one delegation, 60 seconds shared with answer/repair.
- Reserve two model calls for answer/repair; 16KiB todo state, 128KiB messages.
- No shell, host files, arbitrary network tools, summarization or implicit offload.
- Default Deep Agents only after offline/runtime/memory acceptance; region brief unchanged.
- Native execution selected as a routine implementation choice; no per-task workers.

## Review Focus

- Child and provider retries must not receive fresh counters or a new deadline.
- Native tool args, names and IDs must be checked before any lookup side effect.
- SDK automatic middleware must not expose general-purpose children or file tools.
- Ambiguous-place resume must select the route from resolved places and dates.
- Answer/repair, malformed provider output and concurrency must retain one terminal outcome.

## Detailed Implementation Plan

### Task 1: Shared budgets and native provider adapter

**Files:** create `bench/src/guide/research_budget.py`; modify
`bench/src/guide/model.py` and `bench/src/guide/embeddings.py`; create
`bench/tests/unit/test_guide_research_budget.py`; extend
`bench/tests/unit/test_guide_model.py` and `bench/tests/unit/test_guide_embeddings.py`.
**Interfaces:** `ResearchBudget(clock, deadline)` exposes model/attempt/tool/lookup
charging, two-call final reserve, delegation and state-size checks. Native model
method accepts LangChain messages/tools and the same budget; structured decide
accepts an optional budget for final answer and repair.

Pinned SDK recipe confirmed by reading installed 0.7.46: register a named
`HarnessProfile` with `general_purpose_subagent.enabled=False` and
`excluded_middleware={'SummarizationMiddleware'}`. The model adapter identifies
that profile. Replace `FilesystemMiddleware` with the same named middleware
configured with `tools=['read_file']`, `tool_token_limit_before_evict=None`, and
`human_message_token_limit_before_evict=None`. Use only an in-memory StateBackend.
The SDK requires read_file during construction. Set the profile's excluded_tools
to all filesystem tool names; the SDK strips these tools from model requests and
rejects execution, and our allowlist independently rejects them. This replaces
the initial tools=[] recipe after its constructor failure was reproduced.
The parent adds TodoListMiddleware and one compiled named child graph. The child
adds neither todo nor delegation. Its own create_deep_agent receives no subagents.
Both add a budget middleware checking tool calls before handler invocation and
model/tool outputs before returning updates. Reject a response with more than
one native call before running any handler. File tools are absent, not merely
discouraged by a prompt. Check the actual bound tool inventory in tests.

- [x] Write failing tests for all exact counters, deadline, reserve, retries,
  malformed tool calls and the existing request pacer.
- [x] Run focused tests and observe failures before implementation.
- [x] Implement counters and a BaseChatModel-compatible provider adapter without
  changing default structured calls or region-brief one-attempt behavior.
- [x] Run focused budget/model tests and existing model regressions.

### Task 2: Real bounded SDK research

**Files:** create `bench/src/guide/deep_research.py` and
`bench/tests/unit/test_guide_deep_research.py`; update `bench/pyproject.toml`,
`bench/uv.lock`, `bench/runtime/requirements.in`, `bench/runtime/requirements.txt`.
**Interfaces:** `research(model, lookups, question, dates, budget, emit_lookup)`
executes actual SDK graphs and returns control without publishing answer text.
The injected callback is `(name: str, args: dict) -> Outcome`: it emits the
existing running/completed steps and calls Lookups.run. `research` returns
`ResearchResult(partial: bool, refusals: list[str])` on completion or evidence
exhaustion, and raises ModelFailure for provider/configuration/malformed output;
`ResearchBudgetExceeded` distinguishes deadline and shared counter/state limits.

The runner collects refused/failed lookup reasons. A failed live lookup with no
previous live records raises `ResearchServiceUnavailable`; with some live records
it marks partial. Lookup/tool/model/state exhaustion ends research and permits
the outer answer only from actual collected evidence, marking partial. An expired
deadline stops as budget_exhausted. Malformed/forbidden calls and provider failure
stop as model_failed (only the normalized category enters model_failure); a live
failure without live evidence stops as service_unreachable. No ledger records
means no_grounds. Internal SDK prose is ignored. Final answer/repair share counters.

- [x] Verify installed 0.7.46 customization interfaces; resolve compatible locks.
- [x] Write failing deterministic SDK tests for plans, direct and delegated
  lookups, malicious child text, disallowed tools, state bounds, strategy and isolation.
- [x] Implement bounded middleware and a restrictive profile/backend. Parent and
  compiled child share the budget and authoritative lookup callbacks, not prose.
- [x] Run SDK tests, proving no prohibited tool is advertised or executable.

### Task 3: Outer graph and API configuration

**Files:** modify `bench/src/guide/agent.py`, `bench/src/guide/api.py`; create
`bench/src/guide/research_claims.py` for the review-discovered date/grade gap;
extend `bench/tests/unit/test_guide_agent.py`,
`bench/tests/unit/test_guide_runtime.py`,
`bench/tests/contract/test_guide_api_contract.py`.
**Interfaces:** optional research-runtime selector on Agent; startup-validated
`GUIDE_RESEARCH_RUNTIME=deepagents|langgraph`; runtime default subject to Task 4.

- [x] Write failing tests for distinct multiple places/dates, standard-route
  preservation, explicit rollback, ambiguity resume, final validation and terminal SSE.
- [x] Integrate research after scope and before the existing answer/verify nodes.
  Charge final structured generation/repair against the same budget and deadline.
- [x] Run full offline backend tests and lint using extension-capable Python 3.13.

### Task 4: Runtime acceptance and final evidence

**Files:** extend `bench/deploy/memory_fixture.py` and
`bench/deploy/verify-api-memory.py`; update `deployment/guide-free/README.md`,
`deployment/guide-free/env.example`, `docs/features/deep-agents/tasks.md`,
`docs/features/deep-agents/reviews/2026-12-11-implementation.md` and this plan's ledger.

- [x] Extend isolated fake HTTP provider with real native tool responses for a
  multi-place question; assert actual research lookups and one verified answer.
- [x] Build HTTP image and run existing isolated 512MiB/no-swap check including
  synthetic research. Check dependency export/lock reproducibility.
- [x] Run appropriate API regression tests, lint and final whitespace checks.
- [x] Fresh whole-change code review; fix material findings with regression tests.
- [x] Record actual test/memory results; explicitly mark live quality/provider
  comparisons not run. No claim of improved quality without measured evidence.

## Execution ledger

- 2026-12-11: user approved design and implementation. Switched clean source
  checkout to feat/guide-deepagents at origin/main; existing proposal files preserved.
- Ruling: execute inline on the feature branch; no extra worktree is needed for
  this clean checkout. No commit/push/deployment is authorized by design approval.
- Pre-flight: Tasks 1/2 share ResearchBudget and native adapter; Tasks 2/3 share
  callback-owned Lookups and progress events; Task 4 exercises the same native
  adapter and runtime selector. Signatures must be fixed by their tests.
- Scoped preparation review completed by fresh `deep_agents_readiness` using
  EGM implementation-readiness persona/standard. Three Major plan gaps were
  identified: concrete SDK containment recipe, outcome mapping and exact file
  boundaries. All three were specified above before implementation. This is
  one scoped review, not the full five-stage EGM protocol.
- Final: fixed three Important review findings — date/grade anchoring, embedding
  deadline and native completion normalization — eight regressions RED→GREEN.
- Acceptance: fixed nested SDK lookup SSE delivery — direct/delegated HTTP
  regressions RED→GREEN; default and explicit rollback are also covered.
- Final: full offline suite 580 passed / 43 deselected; lint and whitespace pass;
  runtime pins/hashes reproduce from uv.lock. Final amd64 image passes the
  512MiB/no-swap check; exact identity and sampled result are in reviews/.
- Ruling: keep direct Agent/evaluation legacy defaults while the HTTP app passes
  its activated selector — existing benchmark behavior stays comparable — those
  existing eval runs do not measure the new SDK.
- Final: Ruling: live provider quality/latency was not judged by the reviewer —
  synthetic compatibility is measured separately and live claims remain absent —
  release quality requires a later real-provider evaluation.
- Final: minor (deferred): SDK write_todos ignores extra top-level arguments.
- Final: minor (deferred): generated requirements command retains a temporary
  constraints path; regeneration is documented and actual pins/hashes reproduce.
- Approved scope ends at local implementation/validation. Preserve this branch,
  uncommitted source and design records; no commit, push, PR or deployment.
