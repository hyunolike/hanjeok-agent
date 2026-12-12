from __future__ import annotations

import pytest

from guide.model import RATE_LIMIT_WAITS_S, GuideModel, ModelFailure


def model(*outcomes):
    subject = GuideModel(settings={"name": "x", "temperature": 0, "max_tokens": 10})
    waits: list[float] = []
    queue = list(outcomes)

    def once(system, user, schema, *, timeout):
        outcome = queue.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    subject._decide_once = once
    subject._sleep = waits.append
    return subject, waits


def test_a_rate_limit_is_waited_out_and_tried_again():
    failures = [ModelFailure("rate_limit")] * len(RATE_LIMIT_WAITS_S)
    subject, waits = model(*failures, {"action": "answer"})

    assert subject.decide("s", "u", {}, timeout=60) == {"action": "answer"}
    assert tuple(waits) == RATE_LIMIT_WAITS_S


def test_it_gives_up_after_the_listed_waits():
    subject, waits = model(*[ModelFailure("rate_limit")] * 4)

    with pytest.raises(ModelFailure, match="rate_limit"):
        subject.decide("s", "u", {}, timeout=60)
    assert len(waits) == len(RATE_LIMIT_WAITS_S)


def test_other_failures_are_not_retried():
    subject, waits = model(ModelFailure("authentication"), {"action": "answer"})

    with pytest.raises(ModelFailure, match="authentication"):
        subject.decide("s", "u", {}, timeout=60)
    assert waits == []


def test_it_does_not_wait_past_the_questions_deadline():
    subject, waits = model(ModelFailure("rate_limit"), {"action": "answer"})

    with pytest.raises(ModelFailure):
        subject.decide("s", "u", {}, timeout=6)
    assert waits == []


def test_without_a_key_the_failure_is_configuration_and_names_no_secret():
    with pytest.raises(ModelFailure, match="configuration"):
        GuideModel().decide("s", "u", {}, timeout=5)


@pytest.mark.parametrize("kind", ["output_limit", "malformed"])
def test_one_unusable_reply_is_asked_for_again(kind):
    subject, waits = model(ModelFailure(kind), {"action": "answer"})

    assert subject.decide("s", "u", {}, timeout=60) == {"action": "answer"}
    assert waits == [], "asked again at once; there is nothing to wait out"


def test_a_second_unusable_reply_is_a_failure():
    subject, _ = model(
        ModelFailure("output_limit"), ModelFailure("malformed"), {"action": "answer"}
    )

    with pytest.raises(ModelFailure, match="malformed"):
        subject.decide("s", "u", {}, timeout=60)


def test_a_rate_limit_and_an_unusable_reply_can_both_be_recovered_in_one_call():
    subject, waits = model(
        ModelFailure("rate_limit"), ModelFailure("output_limit"), {"action": "answer"}
    )

    assert subject.decide("s", "u", {}, timeout=60) == {"action": "answer"}
    assert len(waits) == 1


def test_native_calls_use_existing_pacer_and_report_usage(monkeypatch):
    from langchain_core.messages import AIMessage, HumanMessage

    from guide.research_budget import ResearchBudget

    subject, _ = model()
    observed = []

    class Client:
        def bind_tools(self, tools, **kwargs):
            observed.append(('tools', tools))
            assert kwargs['parallel_tool_calls'] is False
            return self

        def invoke(self, messages, **kwargs):
            assert observed[-1][0] == 'paced'
            return AIMessage(content='', tool_calls=[{'id': 'a', 'name': 'policy', 'args': {'query': '등급'}}],
                             usage_metadata={'input_tokens': 5, 'output_tokens': 3, 'total_tokens': 8})

    class Pacer:
        def wait(self, **kwargs):
            observed.append(('paced', kwargs))

    subject._chat = Client()
    monkeypatch.setattr('guide.model.request_pacer', lambda: Pacer())
    b = ResearchBudget(clock=lambda: 0, deadline=60)
    result = subject.native([HumanMessage('q')], [{'name': 'policy'}], budget=b)
    assert result.tool_calls[0]['id'] == 'a'
    assert b.provider_attempts == 1
    assert subject.usage['prompt_tokens'] == 5


def test_structured_final_retries_share_the_physical_budget(monkeypatch):
    from guide.research_budget import ResearchBudget

    subject, _ = model()
    b = ResearchBudget(clock=lambda: 0, deadline=60)
    observed = []

    def once(*args, budget=None, **kwargs):
        budget.attempt()
        observed.append(budget)
        if len(observed) == 1:
            raise ModelFailure('malformed')
        return {'action': 'answer'}

    subject._decide_once = once
    assert subject.decide('s', 'u', {}, timeout=60, budget=b) == {'action': 'answer'}
    assert observed == [b, b] and b.provider_attempts == 2


@pytest.mark.parametrize('finish,arguments,kind,expected_calls', [
    ('length', None, 'output_limit', 2),
    ('content_filter', None, 'refusal', 1),
    ('stop', None, 'malformed', 2),
    ('tool_calls', '[1]', 'malformed', 2),
])
def test_native_http_failures_are_normalized_before_tool_execution(monkeypatch, finish, arguments, kind, expected_calls):
    import httpx
    from langchain_core.messages import HumanMessage
    from langchain_openai import ChatOpenAI

    from guide.research_budget import ResearchBudget

    calls = []

    def respond(request):
        calls.append(request)
        message = {'role': 'assistant', 'content': ''}
        if arguments is not None:
            message['tool_calls'] = [{'id': 'x', 'type': 'function', 'function':
                                     {'name': 'policy', 'arguments': arguments}}]
        return httpx.Response(200, json={'id': 'x', 'created': 0, 'model': 'x', 'object': 'chat.completion',
                                       'choices': [{'index': 0, 'finish_reason': finish, 'message': message}]})

    subject, _ = model()
    subject._chat = ChatOpenAI(model='x', api_key='fixture', max_retries=0,
                              http_client=httpx.Client(transport=httpx.MockTransport(respond)))
    monkeypatch.setattr('guide.model.request_pacer', lambda: type('P', (), {'wait': lambda *a, **k: None})())
    b = ResearchBudget(clock=lambda: 0, deadline=60)
    with pytest.raises(ModelFailure, match=kind):
        subject.native([HumanMessage('q')], [], budget=b)
    assert len(calls) == expected_calls and b.provider_attempts == expected_calls
