# Deep Agents adoption requirements

Date: 2026-12-11
Status: approved with the design on 2026-12-11
Design: [design.md](design.md)

| ID | Requirement and observable acceptance |
| --- | --- |
| DA-001 | Multi-place or multi-date questions execute a real Deep Agents SDK research graph; simple questions keep the current executor. Explicit legacy configuration remains available. |
| DA-002 | The parent can plan and delegate at most one evidence task. The child cannot delegate, submit a public answer, write host files or call arbitrary URLs. |
| DA-003 | Every public fact, citation, path node and ranked list comes from the shared validated lookup ledger and passes the existing final checks. Child prose is not evidence. |
| DA-004 | Parent, child, retries, final answer and repair share the 60-second deadline and the design's request-wide counters. No failure path resets these limits. |
| DA-005 | The existing NVIDIA provider, shared pacer and public failure categories remain in use. The native-tool adapter is tested separately from the current structured-action contract. |
| DA-006 | SSE schemas, ambiguity resume, visit isolation and the region-brief API remain compatible. Internal plan/reasoning text is not published. |
| DA-007 | Reproducible dependencies, offline SDK execution, adversarial contract tests and synthetic research under 512MiB are required before enabling the proposed default. Live-provider and quality results are labeled by what actually ran. |

This adoption does not add a long-running public research endpoint, change the
frontend or authorize deployment. Larger research budgets and cross-session
memory need a later product decision.
