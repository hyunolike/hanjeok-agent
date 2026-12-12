# Deep Agents implementation evidence

Work dates: 2026-12-11 to 2026-12-12
Branch/base: `feat/guide-deepagents` / `6f15dab`
Status: source implementation, offline and final image acceptance pass; HTTP default activated

## Independent review provenance

- `deep_agents_builder_check`: native fresh-context builder check, no material
  planning questions. See the separate original report.
- `deep_agents_readiness`: native fresh-context scoped EGM preparation review;
  read the implementation-readiness persona/standard and current source. Three
  Major planning issues (SDK controls, outcomes, exact file boundary) were made
  explicit before product code. No full five-stage EGM completion is claimed.
- `deep_agents_final_review`: native fresh context, explicit gpt-6.2-astra/high,
  read-only whole-change review including untracked sources, tests and the approved
  design. The reviewer used actual SDK and HTTP mock reproductions and checked
  concurrent request isolation. No expensive full suite was rerun by that agent.

## Test-first implementation

- Missing budget module: collection failed before adding ResearchBudget.
- Missing native method and budget parameter: two model regressions failed
  before implementation; focused budget/model suite then passed 19/19.
- Missing SDK research module: collection failed before adding the actual
  create_deep_agent-based parent and compiled child.
- SDK construction initially rejected empty filesystem tools. Pinned 0.7.46
  requires read_file registration. Explicit profile exclusion plus our independent
  native-call allowlist remove it from advertised tools and reject execution.
  Tests inspect actual parent/child bound tool inventories and forbidden calls.
- Missing Agent runtime selection: four new behavior tests failed before routing
  integration. SDK, budgets, original agent and API tests then passed 140/140.
- A request-local live HTTP timeout regression failed with `(shared=True,5s)`;
  after the fix it uses a shallow request-local copy with remaining-time bound.

## Whole-change findings and fixes

No Critical findings. Three Important findings were accepted and fixed:

1. Date/place/grade claims were not tied together. An October 20 statement could
   cite October 17's different grade. New research-only conservative checks compare
   named place, date and grade against cited typed live records, including actual
   better-date fields. Multi-date graded sentences require an explicit date;
   ambiguous statements use the existing one-repair path, then are withheld.
   Three failing regressions now verify repair and rejection. This remains a
   deterministic rule check, not a general semantic factuality proof.
2. Embedding pacing/HTTP used a fresh timeout. A ContextVar scoped around each
   lookup now supplies the same request budget to the actual shared embedder,
   without mutating a shared client's deadline. Embedding HTTP attempts also
   consume the physical provider counter. The late-dispatch regression failed
   before implementation and now proves no HTTP dispatch after budget expiry.
   Failed live/native/structured I/O checks deadline before category mapping.
3. Native provider completion handling accepted truncated or filtered empty
   messages, while non-object arguments could escape as ValidationError. Four
   regressions through real ChatOpenAI + httpx.MockTransport failed before the
   fix. Finish reasons, empty completion and parsing failures now use normalized
   categories; bounded retries keep the original shared counter.

All eight final-review regressions passed after the fixes; the full offline
backend suite subsequently passed **576 tests**, with **43** integration/costly
checks deselected. Full lint passed. These are local Python 3.13 tests with
extension loading; default mac pyenv Python cannot load SQLite extensions.

## Acceptance-discovered SSE regression

The first complete container exercise found that real SDK lookups populated
the ledger but their running/completed events stayed on the nested SDK stream.
Two new direct/delegated HTTP assertions reproduced the missing events (RED).
Capture the outer graph writer before entering the SDK and pass it to lookup
step emission (GREEN). No mutable global writer or new event schema is used.
The contract now covers direct and delegated paths with both explicit and unset
runtime configuration. Explicit legacy rollback has its own HTTP assertion.
The final full offline suite passed **580 tests / 43 deselected** in 13.25s.
Runtime pins and hashes reproduced from uv.lock, ignoring only the generated
command's different output-file path. Final lint and whitespace checks passed.

## Rulings

- Implement inline on a feature branch in the existing clean checkout, preserving
  unrelated branch history and proposal files. Cost: no extra worktree isolation.
- Keep the pinned SDK and use supported profile exclusions because tools=[] is
  rejected. Cost: read_file remains registered internally; two independent
  boundaries prevent advertising or executing it.
- SDK budget/state exhaustion returns partial from acquired evidence; it is not
  an uncaught exception. Deadline exhaustion stops. The bound test was corrected
  to assert this approved contract and unchanged size/side-effect limits.
- Add research-specific conservative date/grade validation and embedding deadline
  propagation in the review fix pass. Cost: unclear comparative phrasing can be
  withheld after one repair rather than shown.
- Default activation is gated on the final image/memory acceptance. If that gate
  cannot be completed, leave langgraph as default and report the actual blocker.
- Direct Agent construction and the existing evaluation runner retain their
  legacy default; HTTP explicitly passes the selected runtime. Cost: comparisons
  using the unchanged evaluation runner do not measure the new harness.
- The reviewer declined to judge live quality and the limited-container result.
  Measure synthetic runtime acceptance separately and leave real NVIDIA quality,
  latency and concurrency unclaimed. Cost: no provider-quality release evidence.

## Deferred minor findings

- SDK write_todos ignores extra top-level arguments. Todo/state sizes, tool count
  and allowed operations remain bounded, but argument rejection is less strict
  than the domain lookups and task tool.
- Generated requirements header records a temporary constraints-file path. The
  file is an input for regeneration, not for installation. Package pins and hashes
  are committed in the lock/export; a fresh operator can regenerate the constraints
  from uv.lock. Improve the generated header in a later cleanup.

## Image/runtime acceptance

The first Docker build failed with no space left on device. Approved unused build
cache cleanup reclaimed 6.75GB; no application images, volumes or containers were
removed. The amd64 HTTP image then built successfully with hashed dependencies.
The limited-container test uses isolated synthetic data and a fake HTTP model,
with real native tools, SDK parent/child, source checks and SSE.

The separate Neo4j fixture first failed on the full Docker VM filesystem. Its
synthetic data/logs/temp storage now use bounded tmpfs mounts, transaction logs
avoid preallocation, and HTTP browser serving is disabled. Neo4j's JNA requires
an executable temp mount. The separate database gets 2GiB; the API remains capped
at 512MiB, zero swap and one CPU. No user database or application container was
removed. Commands have a finite timeout and test resources are removed in finally.
The API temp tmpfs counts toward its same memory cap.

Final image: `sha256:a534e925022005c851cc0d8e27ba0483111c01f68fe6533e9d8b72498bbd2121`
(amd64, emulated on the ARM host).
[Machine-readable result](2026-12-12-memory.json): passed, five repeated ordinary
questions plus delegated research, invalid citations, same-visit busy and visit
capacity checks; 13,403 synthetic places. Sampled maximum **327,241,728 bytes
(312.08MiB)** at 20ms intervals; cgroup limit **536,870,912**, swap limit **0**, no
OOMKilled flag. The kernel peak file is unavailable, so the sampled maximum is
not an exact absolute peak. No long-duration/concurrent load claim is made.

After the initial successful image acceptance the HTTP default was switched to
deepagents. The default/explicit direct and delegated SSE contracts, full 580-test
suite and a freshly rebuilt exact final image all passed. Explicit langgraph
rollback is tested. Generated dependency pins/hashes reproduce from uv.lock;
the regeneration command is documented in deployment/guide-free/README.md.

Not run: actual NVIDIA inference, provider quality/latency comparison, full
SQLite 60-question evaluation, production deployment and multi-instance load.
