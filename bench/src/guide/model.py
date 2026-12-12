"""The hosted model, asked for one structured object at a time.

Same provider, same pacing and same settings as the bench's answer model
(`bench.models`), because a second provider or a second pacer would make the
guide's numbers and the bench's incomparable. The difference is the schema: the
bench always asks for an answer, the guide asks for a next action.

Standard answers use a strict action schema. Bounded research additionally uses
native tool calls through the same client, request pacer and failure categories.
"""

from __future__ import annotations

import time
from typing import Protocol

from bench.provider import (
    BASE_URL,
    EXTRA_BODY,
    PacingDeadline,
    ProviderFailure,
    api_key,
    diagnostic,
    request_pacer,
)

# Seconds to wait after the provider answers 429, in order, then give up. Against
# the hosted model the limit came in bursts that two short waits did not outlast.
RATE_LIMIT_WAITS_S = (3.0, 6.0, 12.0)


# Replies worth asking for once more. On a published run one question was lost
# to a single reply that ran past the output limit.
UNUSABLE_REPLIES = ("output_limit", "malformed")


class ModelFailure(Exception):
    """No usable object came back. `kind` is a category, never provider text."""

    def __init__(self, kind: str) -> None:
        super().__init__(kind)
        self.kind = kind


class Model(Protocol):
    settings: dict

    def decide(self, system: str, user: str, schema: dict, *, timeout: float) -> dict: ...


class GuideModel:
    def __init__(
        self, *, settings: dict | None = None, rate_limit_waits=RATE_LIMIT_WAITS_S
    ) -> None:
        from bench.models import _default_settings

        self.settings = dict(settings or _default_settings())
        self._chat = None
        self._sleep = time.sleep
        self._waits = tuple(rate_limit_waits)
        # What the provider reported, summed. An evaluation reads the difference
        # before and after a question.
        self.usage = {"model_calls": 0, "prompt_tokens": 0, "completion_tokens": 0}

    def _client(self):
        if self._chat is None:
            from langchain_openai import ChatOpenAI

            try:
                key = api_key()
            except ValueError:
                raise ModelFailure("configuration") from None
            self._chat = ChatOpenAI(
                model=self.settings["name"],
                api_key=key,
                base_url=BASE_URL,
                extra_body=EXTRA_BODY,
                temperature=self.settings["temperature"],
                max_tokens=self.settings["max_tokens"],
                max_retries=0,
                timeout=60,
            )
        return self._chat

    def decide(self, system, user, schema, *, timeout, budget=None):
        """One structured object, retried for a rate limit or one unusable reply.

        The bench never retries, because a retried call would blur what one
        measured call costs. A visitor waiting on an answer is a different
        case: a rate limit clears in seconds and the question's own deadline
        already bounds how long this may take.
        """
        started = time.monotonic()
        left = lambda: timeout - (time.monotonic() - started)  # noqa: E731
        waits = list(self._waits)
        again = True
        while True:
            try:
                options = {"timeout": left()}
                if budget is not None:
                    options['budget'] = budget
                return self._decide_once(system, user, schema, **options)
            except ModelFailure as failure:
                if failure.kind == "rate_limit" and waits and left() > waits[0] + 5:
                    self._sleep(waits.pop(0))
                elif failure.kind in UNUSABLE_REPLIES and again and left() > 5:
                    # A reply that ran to the output limit or was not the
                    # object asked for. The same request usually comes back
                    # well-formed; asked once more, never in a loop.
                    again = False
                else:
                    raise

    def _decide_once(self, system, user, schema, *, timeout, budget=None):
        from langchain_core.messages import HumanMessage, SystemMessage
        from openai import APIError, LengthFinishReasonError

        started = time.monotonic()
        chat = self._client()
        try:
            request_pacer().wait(timeout=timeout)
            remaining = timeout - (time.monotonic() - started)
            if budget is not None:
                remaining = min(remaining, budget.remaining())
            if remaining <= 0:
                raise PacingDeadline("no time left after pacing")
            if budget is not None:
                budget.attempt()
            result = chat.with_structured_output(
                schema, method="json_schema", strict=True, include_raw=True
            ).invoke([SystemMessage(system), HumanMessage(user)], timeout=remaining)
        except PacingDeadline:
            raise ModelFailure("deadline") from None
        except LengthFinishReasonError:
            raise ModelFailure("output_limit") from None
        except APIError as error:
            # Only the category is kept. Provider messages can carry request
            # contents, and nothing downstream needs them.
            if budget is not None:
                budget.remaining()
            raise ModelFailure(diagnostic(ProviderFailure(error))["kind"]) from None
        reported = getattr(result.get("raw"), "usage_metadata", None) or {}
        if budget is not None:
            budget.remaining()
        self.usage["model_calls"] += 1
        self.usage["prompt_tokens"] += reported.get("input_tokens", 0)
        self.usage["completion_tokens"] += reported.get("output_tokens", 0)
        parsed = result.get("parsed")
        if not isinstance(parsed, dict) or result.get("parsing_error") is not None:
            raise ModelFailure("malformed")
        return parsed

    def native(self, messages, tools, *, budget):
        """Native tools for the research graph; retries share the request budget."""
        waits, again = list(self._waits), True
        while True:
            try:
                return self._native_once(messages, tools, budget=budget)
            except ModelFailure as failure:
                if failure.kind == 'rate_limit' and waits and budget.remaining() > waits[0] + 5:
                    self._sleep(waits.pop(0))
                elif failure.kind in UNUSABLE_REPLIES and again and budget.remaining() > 5:
                    again = False
                else:
                    raise

    def _native_once(self, messages, tools, *, budget):
        from langchain_core.messages import AIMessage
        from openai import APIError, LengthFinishReasonError
        from pydantic import ValidationError

        chat = self._client()
        bound = chat.bind_tools(tools, parallel_tool_calls=False) if tools else chat
        try:
            request_pacer().wait(timeout=budget.remaining())
            budget.attempt()
            result = bound.invoke(messages, timeout=budget.remaining())
        except PacingDeadline:
            raise ModelFailure('deadline') from None
        except LengthFinishReasonError:
            raise ModelFailure('output_limit') from None
        except APIError as error:
            budget.remaining()
            raise ModelFailure(diagnostic(ProviderFailure(error))['kind']) from None
        except (ValidationError, ValueError, TypeError):
            raise ModelFailure('malformed') from None
        if not isinstance(result, AIMessage) or result.invalid_tool_calls:
            raise ModelFailure('malformed')
        budget.remaining()
        finish = result.response_metadata.get('finish_reason')
        if finish == 'length':
            raise ModelFailure('output_limit')
        if finish == 'content_filter' or result.additional_kwargs.get('refusal'):
            raise ModelFailure('refusal')
        if not result.tool_calls and not result.content:
            raise ModelFailure('malformed')
        reported = result.usage_metadata or {}
        self.usage['model_calls'] += 1
        self.usage['prompt_tokens'] += reported.get('input_tokens', 0)
        self.usage['completion_tokens'] += reported.get('output_tokens', 0)
        return result

    def decide_region(self, system, user, schema, *, timeout):
        """A single paced attempt; the daily batch owns persisted retry allowance."""
        return self._decide_once(system, user, schema, timeout=timeout)
