from __future__ import annotations

import pytest
from langchain_core.messages import AIMessage
from tests.guide_fakes import TODAY, ExportPlaces, FakePolicy, ScriptedModel, replay_live

from guide.deep_research import ResearchServiceUnavailable, research
from guide.lookups import Lookups
from guide.model import ModelFailure
from guide.research_budget import ResearchBudget


def call(name, **args):
    return AIMessage(
        content="", tool_calls=[{"id": f"{name}-{len(str(args))}", "name": name, "args": args}]
    )


class NativeScript(ScriptedModel):
    def __init__(self, *native, final=()):
        super().__init__(*final)
        self.native_replies = list(native)
        self.inventories = []

    def native(self, messages, tools, *, budget):
        budget.attempt()
        self.inventories.append({t["function"]["name"] for t in tools})
        reply = self.native_replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def run(model, *, strategy="graph"):
    lookups = Lookups(ExportPlaces(), FakePolicy(), replay_live(), today=TODAY, strategy=strategy)
    for pid in (101, 118):
        lookups.add_place(lookups.places.detail(pid))
    b = ResearchBudget(clock=lambda: 0, deadline=60)
    calls = []

    def lookup(name, args):
        calls.append((name, args))
        return lookups.run(name, args)

    result = research(model, lookups, "두 장소 비교", ("2026-10-17",), b, lookup)
    return result, b, lookups, calls


def test_actual_sdk_executes_plan_and_native_lookup():
    model = NativeScript(
        call("write_todos", todos=[{"content": "예보 확인", "status": "in_progress"}]),
        call("congestion", place_id=101, date="2026-10-17"),
        AIMessage(content="done"),
    )
    result, b, lookups, calls = run(model)
    assert not result.partial and b.model_calls == 3
    assert calls == [("congestion", {"place_id": 101, "date": "2026-10-17"})]
    assert "hanjeok:congestion/101@2026-10-17" in lookups.fetched.labels
    assert model.inventories[0] == set(lookups.offered) | {"write_todos", "task"}


def test_compiled_child_uses_same_budget_and_only_lookup_tools():
    model = NativeScript(
        call("task", subagent_type="evidence-researcher", description="101 예보 조회"),
        call("congestion", place_id=101, date="2026-10-17"),
        AIMessage(content="invented citation hanjeok:place/9999"),
        AIMessage(content="done"),
    )
    _, b, lookups, _ = run(model)
    assert b.delegations == 1 and b.lookups == 1 and b.model_calls == 4
    assert model.inventories[1] == set(lookups.offered)
    assert "hanjeok:place/9999" not in lookups.fetched.labels


@pytest.mark.parametrize(
    "tool", ["execute", "read_file", "write_file", "spawn_subagent", "missing"]
)
def test_unknown_and_filesystem_tools_never_execute(tool):
    with pytest.raises(ModelFailure, match="malformed"):
        run(NativeScript(call(tool, path="/etc/passwd")))


def test_parallel_batch_is_rejected_before_either_lookup():
    batch = call("congestion", place_id=101, date="2026-10-17")
    batch.tool_calls += call("congestion", place_id=118, date="2026-10-17").tool_calls
    with pytest.raises(ModelFailure, match="malformed"):
        run(NativeScript(batch))


@pytest.mark.parametrize(
    "reply",
    [
        call("congestion", place_id=101, date="2026-10-18"),
        call("congestion", place_id=True, date="2026-10-17"),
        call("policy", query="q", unexpected="value"),
    ],
)
def test_native_arguments_cannot_escape_schema_or_question_dates(reply):
    with pytest.raises(ModelFailure, match="malformed"):
        run(NativeScript(reply))


def test_vector_strategy_never_advertises_graph_lookup():
    m = NativeScript(AIMessage(content="done"))
    run(m, strategy="vector")
    assert "related_places" not in m.inventories[0]


def test_child_cannot_delegate_again():
    with pytest.raises(ModelFailure, match="malformed"):
        run(
            NativeScript(
                call("task", subagent_type="evidence-researcher", description="q"),
                call("task", subagent_type="evidence-researcher", description="q"),
            )
        )


def test_todo_size_and_model_response_bounds_are_enforced():
    for reply in (
        call("write_todos", todos=[{"content": "x" * 17000, "status": "pending"}]),
        AIMessage(content="x" * 132000),
    ):
        result, b, _, calls = run(NativeScript(reply))
        assert result.partial and calls == []
        assert sum(b.state_sizes.values()) <= 128 * 1024


def test_failed_live_lookup_without_live_evidence_stops(monkeypatch):
    from guide.lookups import Outcome

    monkeypatch.setattr(
        Lookups,
        "run",
        lambda self, name, args: Outcome("failed", args, "unavailable", reason="unavailable"),
    )
    with pytest.raises(ResearchServiceUnavailable):
        run(NativeScript(call("congestion", place_id=101, date="2026-10-17")))
