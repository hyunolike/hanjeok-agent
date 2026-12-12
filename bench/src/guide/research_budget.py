"""One request's limits, shared by parent, child, final answer and retries."""

from __future__ import annotations

import json
from collections.abc import Callable
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field

from guide.model import ModelFailure

_LOOKUP_BUDGET: ContextVar[ResearchBudget | None] = ContextVar(
    "research_lookup_budget", default=None
)


@contextmanager
def lookup_budget(budget):
    token = _LOOKUP_BUDGET.set(budget)
    try:
        yield
    finally:
        _LOOKUP_BUDGET.reset(token)


def current_lookup_budget():
    return _LOOKUP_BUDGET.get()


class BudgetExceeded(ModelFailure):
    """An expected bounded stop; never resets counters or restarts research."""


@dataclass
class ResearchBudget:
    clock: Callable[[], float]
    deadline: float
    model_calls: int = 0
    provider_attempts: int = 0
    tools: int = 0
    lookups: int = 0
    delegations: int = 0
    state_sizes: dict[str, int] = field(default_factory=dict)

    def remaining(self) -> float:
        remaining = self.deadline - self.clock()
        if remaining <= 0:
            raise BudgetExceeded("deadline")
        return remaining

    def _charge(self, counter: str, limit: int) -> None:
        self.remaining()
        value = getattr(self, counter)
        if value >= limit:
            raise BudgetExceeded("budget")
        setattr(self, counter, value + 1)

    def model(self, *, final: bool = False) -> None:
        self._charge("model_calls", 6 if final else 4)

    def attempt(self) -> None:
        self._charge("provider_attempts", 12)

    def tool(self) -> None:
        self._charge("tools", 8)

    def lookup(self) -> None:
        self._charge("lookups", 3)

    def delegate(self) -> None:
        self._charge("delegations", 1)

    def state(self, owner: str, value: dict) -> None:
        """Validate aggregate retained snapshots before accepting a graph update."""
        self.remaining()
        try:
            encode = lambda item: json.dumps(  # noqa: E731
                item, ensure_ascii=False, allow_nan=False, separators=(",", ":")
            ).encode()
            size = len(encode(value))
            notes = len(encode({k: value[k] for k in ("todos", "files") if k in value}))
        except (TypeError, ValueError):
            raise ModelFailure("malformed") from None
        if (
            notes > 16 * 1024
            or size + sum(v for k, v in self.state_sizes.items() if k != owner) > 128 * 1024
        ):
            raise BudgetExceeded("context_budget")
        self.state_sizes[owner] = size
