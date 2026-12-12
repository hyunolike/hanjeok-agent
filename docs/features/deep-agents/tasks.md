# Deep Agents adoption status

Updated: 2026-12-12
Baseline: remote main `6f15dab`; branch `feat/guide-deepagents`

## Completed preparation

- [x] Read the project workflow, current guide implementation and latest remote history.
- [x] Identify the native-tool adapter gap, existing lookup/citation boundaries,
  current 512MiB runtime dependencies and the recent LexWatch failure-mode record.
- [x] Write proposed requirements and design; mark builder choices as proposals.

## Before product code

- [x] Fresh-context builder check of the written design; no material planning questions.
  [Actual report](reviews/2026-12-11-builder-check.md).
- [x] User approved the written design and implementation.
- [x] Scoped fresh EGM implementation-readiness review using its bundled persona
  and standard; three material planning gaps were specified before implementation.
  This is not a full five-stage EGM review.
- [x] Read writing-plans and derive [implementation steps](implementation-plan.md).
- [x] Establish a feature branch from current remote main; preserve proposal files.

## Implementation and verification after approval

- [x] DA-001/002: SDK runtime, deterministic selection, parent and bounded child.
- [x] DA-003/006: shared ledger, public SSE, final checks and ambiguity behavior.
- [x] DA-004/005: native-tool provider adapter, shared pacer and request budgets.
- [x] DA-007: lock/export dependencies and extend isolated research memory check.
- [x] Baseline 94 focused tests; initial full 564, follow-up 568; after final
  review fixes full backend 576 passed / 43 integration or costly checks deselected.
  Full ruff check passes. No NVIDIA inference or quality benchmark has run.
- [x] Independent whole-change review completed; three Important findings
  reproduced in eight failing regressions and fixed, then full 576/576 passed.
- [x] Final SDK/SSE/default/rollback regressions: full backend 580 passed,
  43 integration/costly checks deselected; lint and whitespace checks pass.
- [x] Complete final 512MiB/no-swap image check and confirm the application default.
- [x] Record actual validation, any provider/quality checks not run and next steps.

The SDK is installed and executable locally. The final amd64 HTTP image builds
and passes the isolated synthetic research check with 13,403 fixture places,
512MiB memory and zero swap. The 20ms sampled maximum is 327,241,728 bytes
(312.08MiB); kernel memory.peak is unavailable in this environment. See the
[exact image/result](reviews/2026-12-12-memory.json) and
[implementation evidence](reviews/2026-12-11-implementation.md).

The HTTP application's default is now deepagents for resolved multi-place/date
questions; explicit GUIDE_RESEARCH_RUNTIME=langgraph restores the legacy route.
Direct Agent construction and the existing evaluation runner retain their legacy
default. At that initial local completion, actual NVIDIA checks, commits and
deployment had not run. The subsequently authorized operational work is below.

## Follow-up approved 2026-12-12

The user requested proceeding with the remaining real-provider verification,
commit and deployment. This supersedes the previous local-only execution scope.

- [x] Check real NVIDIA native-tool compatibility using the existing account.
- [x] Initial actual 60-case run: answered 37 / declined 12 / failed 11,
  strict success 37/60; the original failed result is preserved. Only 10 cases
  selected research. Final fixed date-only actual rerun passed 10/10; not blended
  into the original score. Existing policy/related-source weaknesses remain.
- [x] Provider-discovered forecast-topic false positive: four regressions,
  full offline suite 584 passed / 43 deselected; real date comparison now passes.
- [x] Full-set topic delimiter follow-up: twelve topic/grade cases cover ordinary
  and full-width colons; full suite 592 passed / 43 deselected, lint/whitespace pass.
- [x] Feature commits aabe9db/7e1b99d, PR #37 merged as 55e7b8f; all four CI
  jobs passed for the feature and merged main. Native amd64 CI memory check
  passed 50 repetitions, 512MiB/zero swap, kernel max 203.19MiB.
- [x] Publish generated 1.1.0 release and promote through the existing production path.
  Release PR #38 merged as e4e358d, build 48978213619 and release 48978602944 passed.
- [x] Render dep-dcekinavcj2c73cidpig live on e4e358d; ready/status200 and three
  public actual NVIDIA questions passed source/SSE/CORS checks. See
  [production evidence](reviews/2026-12-12-production.json).

Initial five-case comparison and before/after date diagnostics are preserved.
The initial comparison's strict warning-free score is 3/5 in each runtime;
description source warnings were not erased or silently rescored. The existing
60-question set and final date-only follow-up have completed. See
[actual release evidence](reviews/2026-12-12-release.md). The release workflow's
PR-creation permission failure is handled with an operator-created PR from its
generated branch, without broadening repository permissions.

Completed: v1.1.0 is live. Automatic Render deployment was not observed after the
production ref moved, so the same checked commit was explicitly deployed through
the existing CLI. Source coverage weaknesses and provider failures in the original
60-case run remain; this adoption does not claim complete answer quality.
