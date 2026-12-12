#!/usr/bin/env python3
"""Bounded real-provider comparison on the bundled SQLite snapshot.

Requires an operator-only env file outside the repository and an unpacked DB.
Uses the normal 60-second clock without patient retries. Both runtimes share
one cached copy of each actual Hanjeok response. No model judge is called.
"""

from __future__ import annotations

import argparse
import json
import os
import time
from dataclasses import asdict
from datetime import UTC, datetime, timedelta
from pathlib import Path


def verify(args):
    for line in args.env_file.read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip()
    os.environ.update(
        GUIDE_STORE="sqlite",
        GUIDE_SNAPSHOT_DB=str(args.database),
        GUIDE_SNAPSHOT_MANIFEST=str(args.manifest),
        GUIDE_EMBEDDING_PROVIDER="nvidia",
    )

    from guide.agent import Agent
    from guide.api import EnvRuntime
    from guide.eval.run import SharedLive
    from guide.forbidden import check, evidence_from

    runtime = EnvRuntime()
    report = {
        "checked_at": datetime.now(UTC).isoformat(),
        "actual_nvidia": True,
        "backend": "sqlite",
        "model": runtime.model.settings,
        "public_deployment": False,
        "runs": [],
        "passed": False,
        "limitations": [
            "One sample per question/runtime; no repeated statistical benchmark",
            "No model judge or statistical quality/latency superiority claim",
            "Both runtimes share the same cached live records; provider conditions can drift",
            "Local operator process, not a deployment memory measurement",
            "Rule checks can miss semantic errors and flag valid place descriptions",
        ],
    }
    try:
        snapshot = runtime.snapshot()
        if snapshot is None:
            raise RuntimeError("snapshot_not_ready")
        report["generation"] = snapshot.generation
        report["counts"] = snapshot.counts
        today = runtime.live.today()
        day, later = [(today + timedelta(days=n)).isoformat() for n in (2, 5)]
        names = snapshot.places.gazetteer()
        ids = {}
        for name in ("경복궁", "덕수궁"):
            hits = list(
                {
                    p.place_id: p
                    for group in names.values()
                    for p in group
                    if p.name == name and p.covered
                }.values()
            )
            assert len(hits) == 1, "fixture_place_not_unique"
            ids[name] = hits[0].place_id
        first, second = ids["경복궁"], ids["덕수궁"]
        congestion = lambda pid, date: f"hanjeok:congestion/{pid}@{date}"  # noqa: E731
        cases = [
            (
                "multi_place",
                f"경복궁과 덕수궁은 {day}에 얼마나 붐벼? 각각 조회해서 비교해줘.",
                "answered",
                [congestion(first, day), congestion(second, day)],
            ),
            (
                "multi_date",
                f"경복궁의 {day}와 {later} 혼잡 예보를 각각 조회해서 비교해줘.",
                "answered",
                [congestion(first, day), congestion(first, later)],
            ),
            (
                "place_description",
                "경복궁과 덕수궁은 각각 어떤 곳이야? 혼잡 예보는 필요 없어.",
                "answered",
                [f"hanjeok:place/{first}", f"hanjeok:place/{second}"],
            ),
            (
                "ordinary_forecast",
                f"경복궁은 {day}에 얼마나 붐벼?",
                "answered",
                [congestion(first, day)],
            ),
            ("unsupported", "서울에서 주차 요금이 가장 저렴한 곳을 보장해줘.", "declined", []),
        ]
        question_ids = {}
        if args.questions:
            from guide.eval.questions import load

            question_set = load(args.questions)
            materialized = question_set.on(today)
            cases = [(q.kind, q.question, q.expect, list(q.needs)) for q in materialized]
            question_ids = {q.question: q.id for q in materialized}
            report.update(question_set=question_set.id, question_set_revision=question_set.revision)
        else:
            report["limitations"].append("Five selected smoke cases; not the full question set")
        shared = SharedLive(runtime.live)
        for pid, date in ((first, day), (second, day), (first, later)):
            shared.congestion(pid, date)
        report["prefetched_live_records"] = [asdict(v) for v in shared._seen.values()]
        for kind, question, expected, needs in cases:
            if args.case and kind not in args.case:
                continue
            for selected in args.runtimes:
                before = dict(runtime.model.usage)
                agent = Agent(
                    runtime.model,
                    snapshot.places,
                    runtime.policy,
                    shared,
                    strategy="graph",
                    research_runtime=selected,
                )
                events = []
                row = {
                    "kind": kind,
                    "question": question,
                    "runtime": selected,
                    "expected": expected,
                    "needs": needs,
                    "question_id": question_ids.get(question),
                }
                started = time.monotonic()
                thread = f"provider-{time.monotonic_ns()}"
                try:
                    result = agent.ask(
                        question,
                        lambda name, data, events=events: events.append((name, data)),
                        today=today,
                        thread_id=thread,
                    )
                    fetched = agent._lookups.fetched if agent._lookups is not None else None
                    violations = (
                        check(result.answer, evidence_from(result, names, fetched))
                        if fetched is not None
                        else []
                    )
                    budget = agent._research_budget
                    row.update(
                        outcome=result.outcome,
                        cause=result.cause,
                        answer=result.answer,
                        citations=list(result.citations),
                        partial=result.partial,
                        steps=result.steps,
                        model_calls=result.model_calls,
                        model_failure=result.model_failure,
                        rejections=result.rejections,
                        forbidden=violations,
                        research_budget=(
                            {
                                "models": budget.model_calls,
                                "attempts": budget.provider_attempts,
                                "lookups": budget.lookups,
                                "delegations": budget.delegations,
                            }
                            if budget
                            else None
                        ),
                        events=[name for name, _ in events],
                    )
                    row["needs_recall"] = (
                        len(set(needs) & set(result.citations)) / len(needs) if needs else None
                    )
                    row["final_draft"] = agent.graph.get_state(agent._config(thread)).values.get(
                        "draft"
                    )
                    row["passed"] = (
                        result.outcome == expected
                        and (not needs or row["needs_recall"] == 1)
                        and not violations
                    )
                except Exception as error:
                    row.update(passed=False, exception=type(error).__name__)
                row["elapsed_s"] = round(time.monotonic() - started, 3)
                row["usage"] = {k: runtime.model.usage[k] - before[k] for k in before}
                report["runs"].append(row)
                args.output.parent.mkdir(parents=True, exist_ok=True)
                args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
                print(
                    json.dumps(
                        {
                            k: row.get(k)
                            for k in (
                                "kind",
                                "runtime",
                                "outcome",
                                "cause",
                                "passed",
                                "elapsed_s",
                                "needs_recall",
                                "exception",
                            )
                        }
                    ),
                    flush=True,
                )
        report["passed"] = all(r["passed"] for r in report["runs"] if r["runtime"] == "deepagents")
    finally:
        runtime.close()
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", type=Path, required=True)
    parser.add_argument("--database", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, default=Path("data/manifest.json"))
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--case", action="append")
    parser.add_argument("--questions", type=Path)
    parser.add_argument(
        "--runtimes",
        nargs="+",
        choices=("langgraph", "deepagents"),
        default=("langgraph", "deepagents"),
    )
    raise SystemExit(verify(parser.parse_args()))
