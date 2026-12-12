from __future__ import annotations

import pytest

from guide.research_budget import BudgetExceeded, ResearchBudget


def budget():
    return ResearchBudget(clock=lambda: 0.0, deadline=60.0)


def test_parent_and_child_leave_two_model_calls_for_answer_and_repair():
    b = budget()
    for _ in range(4):
        b.model()
    with pytest.raises(BudgetExceeded):
        b.model()
    b.model(final=True)
    b.model(final=True)
    with pytest.raises(BudgetExceeded):
        b.model(final=True)
    assert b.model_calls == 6


@pytest.mark.parametrize(
    ("method", "limit"), [("attempt", 12), ("tool", 8), ("lookup", 3), ("delegate", 1)]
)
def test_limits_are_charged_before_dispatch(method, limit):
    b = budget()
    for _ in range(limit):
        getattr(b, method)()
    with pytest.raises(BudgetExceeded):
        getattr(b, method)()


def test_deadline_is_shared_and_expired_dispatch_is_never_charged():
    b = ResearchBudget(clock=lambda: 61.0, deadline=60.0)
    with pytest.raises(BudgetExceeded, match="deadline"):
        b.attempt()
    assert b.provider_attempts == 0


def test_parent_and_child_state_is_bounded_together_before_update():
    b = budget()
    b.state("parent", {"messages": "x" * 70000})
    with pytest.raises(BudgetExceeded):
        b.state("child", {"messages": "x" * 70000})
    assert "child" not in b.state_sizes
    with pytest.raises(BudgetExceeded):
        b.state("parent", {"todos": "x" * (16 * 1024)})


def test_counter_and_state_are_request_local():
    a, b = budget(), budget()
    a.lookup()
    a.state("parent", {"messages": "a"})
    assert b.lookups == 0 and b.state_sizes == {}
