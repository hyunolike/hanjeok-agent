# Deep Agents research inside the Hanjeok guide

Date: 2026-12-11
Status: approved by the user on 2026-12-11; implementation authorized, deployment excluded
Follow-up 2026-12-12: user authorized continuing with actual-provider checks,
commit and deployment. The original local-only scope below records the first approval.
Baseline: remote main `6f15dab6e9ebe356c72596bf6c0a0979f4a810a3`

## Intent and existing decisions

The user requested adopting Deep Agents after discussing a bounded research
extension to the existing LangGraph guide. This proposal applies it to questions
that name more than one place or date. It keeps short questions on the current
path and preserves the service's factual and ranking checks.

The user chose the library and then approved this written design. The routing
rule, limits and rollout originated as builder proposals. This change does not claim a
measured improvement in answer quality, latency or cost.

Existing contracts remain authoritative:

- `specs/002-hanjeok-guide-agent/spec.md`
- `specs/002-hanjeok-guide-agent/contracts/guide-api.md`
- `specs/002-hanjeok-guide-agent/contracts/region-brief.md`
- `bench/src/guide/{agent,lookups,citations,model,scope}.py`

## Approaches

1. **Extend the existing graph's research stage — proposed.** Deep Agents plans
   and optionally delegates one bounded evidence-gathering task. The outer graph
   still resolves ambiguity, writes the answer and verifies it. This reuses the
   current API, UI, source checks and rollback path.
2. **Replace the whole question graph.** This also requires rebuilding ambiguity
   handling, conversation state and event delivery. That work is unnecessary for
   the requested adoption and increases the migration surface.
3. **Create a separate research product and endpoint.** This can support much
   longer investigations, but needs new product, latency and UI contracts. It is
   deferred from this implementation.

## Observable behavior

- After the existing rule-based scope and ambiguity handling, use research when
  the resolved question has at least two distinct place IDs or two distinct dates.
  A question that merely contains several words does not trigger research.
- Single-place/single-date questions retain the existing behavior, including the
  mandatory dated alternatives and event lookups.
- Research emits the existing public lookup steps and their real results. Internal
  plans, private reasoning and unverified agent messages are not SSE answer text.
- All answers still pass through the existing answer and verification nodes.
  Existing citation sheets, path nodes, dates and ranked lists keep their meaning.
- More work than the budget allows produces the existing partial or stopped
  outcome; the system does not invent missing comparisons.

## Runtime composition

Keep `scope -> act/research -> answer -> verify` in `guide.agent.Agent`.
Introduce a `guide.deep_research` module that creates a real SDK graph through
`deepagents.create_deep_agent`. Calling a similarly named local function or only
adding the dependency is not implementation acceptance.

The research parent receives the resolved question, dates and already fetched
records. It can maintain a bounded todo plan and invoke at most one named
`evidence-researcher`. The child receives only the selected subtask and the known
records needed for it. It cannot spawn children or submit the final public answer.
For smaller comparisons the parent can run the lookups directly.

Both parent and child call wrappers over the existing `Lookups.run`, with the
same offered-tool set for the graph or vector retrieval strategy. No alternative
SQL, HTTP fetcher or ranking implementation is introduced. Only actual successful
lookup results enter the authoritative fetched ledger. Child prose and citation
claims cannot add records to it. Execute lookup mutations serially within a
request; reject unsupported parallel tool batches rather than racing this ledger.

The research stage returns control to the existing answer node. Its final message
is an internal completion signal, never a user answer or an independent evidence
source. Preserve the existing one-repair verification behavior.

## Provider and SDK compatibility

The current GuideModel uses strict JSON-schema actions and does not implement
native tool calls. Add an explicit native-tool adapter for Deep Agents using the
existing NVIDIA ChatOpenAI client and shared request pacer. Keep the current
`Model.decide` contract for standard answers, tests and region briefs.

The adapter must expose normal LangChain tool-call and usage metadata, use
`max_retries=0` in the underlying client, normalize provider failures to existing
public categories, and charge retries before dispatch. Do not bypass the shared
pacer, add credentials or silently choose another provider/model. Unit tests must
exercise tool schemas, ToolMessage IDs, malformed calls and provider failures.

Use the previously examined `deepagents==0.7.46` as the initial compatibility
candidate. Confirm its actual installed interfaces before implementation; pin
the accepted SDK and compatible LangChain/LangGraph versions in `uv.lock` and
the HTTP-runtime lock. If this version cannot satisfy the controls below,
report the incompatibility before proposing an alternative version.

## Limits and allowed capabilities

- Preserve the current 60-second question deadline across both graphs, pacing,
  provider retries, lookups, answer generation and repair.
- Retain at most three evidence lookup attempts, including refused/failed calls.
  Parent and child share that counter; delegation never creates extra allowance.
- Research gets at most six logical model calls and twelve physical provider
  attempts in total, including the final answer, repair and retries. Reserve two
  logical calls for answer and repair. Check counters before each dispatch.
- Planning, delegation and lookup tools share an eight-call tool budget. At most
  one child invocation is allowed. No recursive or dynamic delegation.
- Use request-local virtual state only: at most 16KiB of todo/scratch contents and
  128KiB of serialized research messages/state. Stop before an oversized update
  is accepted. No cross-visit memory or new persistent research checkpoint store.
- Disable automatic summarization and implicit large-output offload unless they
  are demonstrably routed through the same counters and state limits. Initial
  implementation disables them. Do not enable shell, host filesystem, arbitrary
  web access, dynamic tool discovery or extra general-purpose subagents.
- The current clarification checkpoint contract remains; do not claim new
  crash-safe or exactly-once research execution.

## Configuration and migration

Add `GUIDE_RESEARCH_RUNTIME=deepagents|langgraph`, validated at startup. The
proposed application default is `deepagents` for the complex-question rule above;
`langgraph` routes those questions through the existing executor. Ordinary questions
use the existing executor in either setting. An invalid value fails startup.

Enable the proposed default in the deliverable only after the offline acceptance,
dependency checks and 512MiB image verification pass. Record provider compatibility
separately: a real-provider check that was not run is not a passing result. Any
default change blocked by verification must be reported for a user decision.

Runtime failure does not silently restart a question through the legacy path.
This avoids duplicated calls and hidden budget resets. A configuration rollback
affects subsequent requests. Region-brief authentication, one-call behavior and
the public API schemas are outside this runtime selection.

Build the implementation from current remote main, preserving the already merged
region-brief feature. The present local checkout is an older clean CI branch.
No commit, push, PR merge, production environment edit or deployment is included
without a subsequent instruction.

## Acceptance and evidence

1. Test real SDK construction and execution using a deterministic model: plan,
   direct lookup, delegated lookup, return to outer answer, existing verification.
2. Keep standard-route tests unchanged where behavior is unchanged. Run research
   tests on graph and vector tool sets, multiple places/dates and ambiguous-place
   resume. Prove the routing predicate and explicit legacy configuration.
3. Prove parent/child budgets, failed/refused lookups, provider retries, deadline
   exhaustion, prohibited tools, state bounds and request/visit isolation.
4. Prove child-invented citations, ranking changes, unknown IDs and mismatched dates
   cannot bypass existing gates. A failed draft is never an SSE answer.
5. Verify one terminal SSE outcome and existing step/path/citation contracts.
   Region-brief unit/contract tests remain green on the updated baseline.
6. Run backend unit and contract suites, lint, runtime dependency export checks
   and the existing isolated 512MiB container check without swap. Add a synthetic
   research execution to that memory check; readiness alone is insufficient.
7. Keep live-provider smoke and same-input quality/latency/token comparison outside
   ordinary CI. Record actual runs and failure categories; no unperformed quality
   comparison is presented as improvement.
8. Perform an independent preparation review before code and final review after
   verification. Record only reviews actually completed and their remaining issues.

## Reference material

- Deep Agents customization: https://docs.langchain.com/oss/python/deepagents/customization
- Subagent restrictions and customization: https://docs.langchain.com/oss/python/deepagents/subagents
- Existing local LexWatch adoption record:
  `/Users/hyuno/Obsidian/Workspace/projects/lexwatch/2026-12-09-deep-agents-도입과-운영-전환/2026-12-09-deep-agents-도입과-운영-전환.md`

Public documentation may describe a newer SDK. The installed pinned version is
the implementation source of truth. The LexWatch record is a reference for
failure modes, not proof of Hanjeok compatibility or a source of private data.
