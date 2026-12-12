"""One question end to end, with a scripted model and recorded Hanjeok responses."""

from __future__ import annotations

from datetime import date

import pytest
from tests.guide_fakes import (
    TODAY,
    ExportPlaces,
    FakePolicy,
    ScriptedModel,
    action,
    answer,
    model_down,
    replay_live,
)

from guide.agent import MAX_LOOKUP_ROUNDS, SYSTEM, Agent, _schema
from guide.live import LiveClient, LiveError
from guide.scope import Turn


@pytest.mark.parametrize('question', [
    '2026-10-17 가람궁과 솔내 한옥마을의 예보를 비교해줘',
    '가람궁의 2026-10-17과 2026-10-20 예보를 비교해줘',
])
def test_complex_research_returns_to_existing_verified_answer(question):
    from langchain_core.messages import AIMessage
    from tests.unit.test_guide_deep_research import NativeScript, call

    m = NativeScript(call('congestion', place_id=101, date='2026-10-17'),
                     AIMessage(content='이 문장은 공개하지 마세요'),
                     final=(answer('가람궁은 2026-10-17 매우혼잡 예보입니다.', 'hanjeok:congestion/101@2026-10-17'),))
    a = Agent(m, ExportPlaces(), FakePolicy(), replay_live(), research_runtime='deepagents')
    events = list(a.stream(question, today=TODAY))
    assert a.result.outcome == 'answered'
    assert a.result.model_calls == 3
    assert events[-3][0] == 'answer' and events[-1][0] == 'done'
    assert all('이 문장은' not in str(data) for _, data in events)


def test_research_fabricated_final_citation_is_never_emitted():
    from langchain_core.messages import AIMessage
    from tests.unit.test_guide_deep_research import NativeScript

    bad = answer('없는 장소입니다.', 'hanjeok:place/9999')
    m = NativeScript(AIMessage(content='done'), final=(bad, bad))
    a = Agent(m, ExportPlaces(), FakePolicy(), replay_live(), research_runtime='deepagents')
    events = list(a.stream('가람궁과 솔내 한옥마을을 비교해줘', today=TODAY))
    assert a.result.cause == 'invalid_citations'
    assert 'answer' not in [kind for kind, _ in events]


def test_explicit_legacy_route_and_simple_questions_do_not_call_native_model():
    for runtime, question in [('langgraph', '가람궁과 솔내 한옥마을을 알려줘'),
                              ('deepagents', '가람궁은 어떤 곳이야?')]:
        a = Agent(ScriptedModel(answer('가람궁을 안내합니다.', 'hanjeok:place/101')),
                  ExportPlaces(), FakePolicy(), replay_live(), research_runtime=runtime)
        list(a.stream(question, today=TODAY))
        assert a.result.outcome == 'answered'


def test_research_route_is_selected_after_ambiguous_place_resume():
    from langchain_core.messages import AIMessage
    from langgraph.checkpoint.memory import InMemorySaver
    from tests.unit.test_guide_deep_research import NativeScript

    saver = InMemorySaver()
    m = NativeScript(AIMessage(content='done'), final=(answer('가람궁을 안내합니다.', 'hanjeok:place/101'),))
    first = Agent(m, ExportPlaces(), FakePolicy(), replay_live(), checkpointer=saver,
                  research_runtime='deepagents')
    list(first.stream('가람궁과 은행나무길을 비교해줘', thread_id='ambiguous-research', today=TODAY))
    assert first.result.outcome == 'ask_user' and m.inventories == []
    second = Agent(m, ExportPlaces(), FakePolicy(), replay_live(), checkpointer=saver,
                   research_runtime='deepagents')
    list(second.stream(thread_id='ambiguous-research', resume=141))
    assert second.result.outcome == 'answered' and len(m.inventories) == 1


def test_research_lookup_timeout_is_request_local_and_uses_remaining_time(monkeypatch):
    from langchain_core.messages import AIMessage
    from tests.unit.test_guide_deep_research import NativeScript, call

    live = replay_live()
    observed = []
    original = LiveClient.congestion

    def congestion(subject, *args):
        observed.append((subject is live, subject._timeout))
        return original(subject, *args)

    monkeypatch.setattr(LiveClient, 'congestion', congestion)
    m = NativeScript(call('congestion', place_id=101, date='2026-10-17'), AIMessage(content='done'),
                     final=(answer('가람궁은 매우혼잡 예보입니다.', 'hanjeok:congestion/101@2026-10-17'),))
    a = Agent(m, ExportPlaces(), FakePolicy(), live, deadline_s=2,
              research_runtime='deepagents')
    list(a.stream('2026-10-17 가람궁과 솔내 한옥마을의 예보를 비교해줘', today=TODAY))
    assert observed and observed[0][0] is False and 0 < observed[0][1] <= 2
    assert live._timeout == 5


@pytest.mark.parametrize('bad', [
    '가람궁은 2026-10-20 매우혼잡 예보입니다.',
    '가람궁은 2026-10-17 보통 예보입니다.',
    '가람궁은 매우혼잡 예보입니다.',
])
def test_research_date_grade_mismatch_is_repaired_or_withheld(bad):
    from langchain_core.messages import AIMessage
    from tests.unit.test_guide_deep_research import NativeScript, call

    source = 'hanjeok:congestion/101@2026-10-17'
    for final, expected in [((answer(bad, source), answer(bad, source)), 'failed'),
                            ((answer(bad, source), answer('가람궁은 2026-10-17 매우혼잡 예보입니다.', source)), 'answered')]:
        model = NativeScript(call('congestion', place_id=101, date='2026-10-17'),
                             AIMessage(content='done'), final=final)
        a = Agent(model, ExportPlaces(), FakePolicy(), replay_live(), research_runtime='deepagents')
        events = list(a.stream('가람궁의 2026-10-17과 2026-10-20 예보를 비교해줘', today=TODAY))
        assert a.result.outcome == expected
        assert len(a.result.rejections) == (2 if expected == 'failed' else 1)
        if expected == 'failed':
            assert not any(kind == 'answer' for kind, _ in events)


QUESTION = "이번 토요일 가람궁 대신 조용한 곳 있어?"
CONGESTION = "hanjeok:congestion/101@2026-10-17"
ALTERNATIVES = "hanjeok:alternatives/101@2026-10-17"
GOOD = answer(
    "10월 17일 가람궁은 매우혼잡 예보입니다. 한적이 정한 순서로 솔내 한옥마을, 물빛 서원, 달맞이 숲길이 대안입니다.",
    CONGESTION,
    ALTERNATIVES,
    "wiki:concepts/alternative-scoring.md",
)
LOOK_BOTH = (
    action("congestion", place_id=101, date="2026-10-17"),
    action("alternatives", place_id=101, date="2026-10-17"),
)


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


def run(model, question=QUESTION, *, strategy="graph", live=None, clock=None, **kwargs):
    events: list[tuple[str, dict]] = []
    agent = Agent(
        model,
        ExportPlaces(),
        FakePolicy(),
        live or replay_live(),
        strategy=strategy,
        clock=clock or Clock(),
    )
    result = agent.ask(
        question, lambda name, data: events.append((name, data)), today=TODAY, **kwargs
    )
    return result, events


def names(events) -> list[str]:
    return [name for name, _ in events]


def finished_steps(events) -> list[dict]:
    return [data for name, data in events if name == "step" and data["status"] != "running"]


def test_answered_steps_then_answer_then_path_then_done():
    result, events = run(ScriptedModel(*LOOK_BOTH, GOOD))

    assert result.outcome == "answered"
    assert [s["kind"] for s in finished_steps(events)] == [
        "scope",
        "resolve",
        "congestion",
        "alternatives",
    ]
    assert [s["index"] for s in finished_steps(events)] == [0, 1, 2, 3]
    assert names(events)[-3:] == ["answer", "path", "done"]
    answer_event = dict(events)["answer"]
    assert [(c["id"], c["kind"]) for c in answer_event["citations"]] == [
        (CONGESTION, "record"),
        (ALTERNATIVES, "record"),
        ("wiki:concepts/alternative-scoring.md", "policy"),
    ]
    assert answer_event["citations"][0]["label"] == "가람궁 혼잡 예보 (10월 17일)"
    assert answer_event["partial"] is False
    assert result.model_calls == 3


@pytest.mark.parametrize("strategy", ["graph", "vector"])
def test_dated_alternative_request_cannot_substitute_semantic_place_search(strategy):
    model = ScriptedModel(
        action("search_places", query="가람궁 대안 목록", region_code="11110"),
        answer("한적이 정한 대안은 솔내 한옥마을, 물빛 서원, 달맞이 숲길입니다.", ALTERNATIVES),
    )
    result, events = run(model, strategy=strategy)
    assert result.outcome == "answered"
    assert ALTERNATIVES in result.citations
    steps = finished_steps(events)
    assert any(s["kind"] == "alternatives" and s["status"] == "ok" for s in steps)
    assert not any(s["kind"] == "search_places" for s in steps)


@pytest.mark.parametrize("question", [QUESTION,
    "2026-10-17 기준 가람궁의 대안 목록을 한적이 정한 순서대로 알려줘."])
def test_alternative_claim_without_dated_alternative_record_is_never_shown(question):
    bad = answer("가람궁의 그날 대안 목록은 한적이 정한 순서입니다.", "hanjeok:place/101")
    result, events = run(ScriptedModel(bad, bad), question=question)
    assert (result.outcome, result.cause) == ("failed", "invalid_citations")
    assert "answer" not in names(events)


def test_dated_replacement_request_cannot_hide_missing_source_with_different_wording():
    bad = answer("한적이 정한 순서로 안내해 드렸습니다.", "hanjeok:place/101")
    result, events = run(ScriptedModel(bad, bad))
    assert (result.outcome, result.cause) == ("failed", "invalid_citations")
    assert "answer" not in names(events)


def test_alternative_policy_question_does_not_force_a_live_list():
    model = ScriptedModel(action("policy", query="대안 점수 기준"),
                          answer("대안 점수는 서비스가 정합니다.", "wiki:concepts/alternative-scoring.md"))
    result, events = run(model, question="2026-10-17 가람궁의 대안 목록 점수 기준은 어떻게 돼?")
    assert result.outcome == "answered"
    assert not any(s["kind"] == "alternatives" for s in finished_steps(events))


def test_citation_choices_follow_only_this_questions_fetched_records():
    model = ScriptedModel(*LOOK_BOTH, GOOD)
    result, _ = run(model)
    assert result.outcome == "answered"
    first = model.calls[0]["schema"]["properties"]["citations"]["items"]["enum"]
    final = model.calls[-1]["schema"]["properties"]["citations"]["items"]["enum"]
    assert "hanjeok:place/101" in first
    assert ALTERNATIVES not in first
    assert CONGESTION in final and ALTERNATIVES in final
    assert f"[{CONGESTION}]" not in final
    assert "hanjeok:place/999999" not in final


def test_model_ignoring_schema_cannot_bypass_citation_gate_with_brackets():
    malformed = answer("가람궁은 매우혼잡 예보입니다.", f"[{CONGESTION}]")
    result, events = run(ScriptedModel(action("congestion", place_id=101,
                                         date="2026-10-17"), malformed, malformed))
    assert (result.outcome, result.cause) == ("failed", "invalid_citations")
    assert "answer" not in names(events)


def test_policy_without_fetched_evidence_can_only_return_empty_citations():
    model = ScriptedModel(action("policy", text="혼잡 등급"),
                          answer("혼잡 등급은 전국 분포 기준입니다.",
                                 "wiki:concepts/congestion-diagnosis.md"))
    run(model, question="혼잡 등급은 어떻게 정해?")
    assert model.calls[0]["schema"]["properties"]["citations"]["maxItems"] == 0


@pytest.mark.parametrize('bad', [
    answer('물빛 서원, 솔내 한옥마을, 달맞이 숲길 순으로 대안입니다.', ALTERNATIVES),
    answer('가람궁은 VERY_CROWDED 예보입니다.', CONGESTION),
])
def test_rank_and_grade_violations_are_repaired_before_answer_event(bad):
    result, events = run(ScriptedModel(*LOOK_BOTH, bad, GOOD))
    assert result.answer == GOOD['answer']
    assert len(result.rejections) == 1
    assert [data['text'] for name, data in events if name == 'answer'] == [GOOD['answer']]


@pytest.mark.parametrize('bad', [
    answer('물빛 서원, 솔내 한옥마을, 달맞이 숲길 순으로 대안입니다.', ALTERNATIVES),
    answer('가람궁은 VERY_CROWDED 예보입니다.', CONGESTION),
])
def test_repeated_rank_and_grade_violations_never_emit_answer(bad):
    result, events = run(ScriptedModel(*LOOK_BOTH, bad, bad))
    assert (result.outcome, result.cause) == ('failed', 'invalid_citations')
    assert len(result.rejections) == 2
    assert 'answer' not in names(events)


def test_scope_and_resolve_are_emitted_before_the_model_is_asked_anything():
    seen_before_first_call: list[str] = []
    events: list[tuple[str, dict]] = []

    class Watching(ScriptedModel):
        def decide(self, *args, **kwargs):
            if not self.calls:
                seen_before_first_call.extend(
                    data["kind"] for name, data in events if name == "step"
                )
            return super().decide(*args, **kwargs)

    agent = Agent(
        Watching(GOOD_AFTER_RESOLVE), ExportPlaces(), FakePolicy(), replay_live(), clock=Clock()
    )
    agent.ask("가람궁은 어떤 곳이야?", lambda name, data: events.append((name, data)), today=TODAY)

    assert seen_before_first_call == ["scope", "resolve"]


GOOD_AFTER_RESOLVE = answer("가람궁은 한빛시 가람구의 옛 궁궐입니다.", "hanjeok:place/101")


def test_a_running_step_is_announced_with_the_index_its_result_replaces():
    _, events = run(ScriptedModel(*LOOK_BOTH, GOOD))

    steps = [data for name, data in events if name == "step"]
    running = [s for s in steps if s["status"] == "running"]
    assert [(s["kind"], s["index"]) for s in running] == [("congestion", 2), ("alternatives", 3)]
    for announced in running:
        final = next(
            s for s in steps if s["index"] == announced["index"] and s["status"] != "running"
        )
        assert final["kind"] == announced["kind"]


def test_no_answer_text_is_emitted_before_the_answer_event():
    _, events = run(ScriptedModel(*LOOK_BOTH, GOOD))

    before = events[: names(events).index("answer")]
    assert "대안입니다" not in repr(before)


def test_the_path_holds_exactly_what_the_lookups_returned():
    _, events = run(ScriptedModel(*LOOK_BOTH, GOOD))

    path = dict(events)["path"]
    places = sorted(n["label"] for n in path["nodes"] if n["kind"] == "place")
    assert places == ["가람궁", "달맞이 숲길", "물빛 서원", "솔내 한옥마을"]
    assert [(e["to"], e["rank"]) for e in path["edges"] if e["kind"] == "alternative"] == [
        ("hanjeok:place/118", 1),
        ("hanjeok:place/124", 2),
        ("hanjeok:place/131", 3),
    ]
    ids = {n["id"] for n in path["nodes"]}
    assert all(e["from"] in ids and e["to"] in ids for e in path["edges"])
    # 166 is related to 가람궁 in the graph, but no lookup returned it.
    assert "hanjeok:place/166" not in ids


def test_a_refused_lookup_is_a_visible_step_and_the_model_is_told_why():
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-12-25"),
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", CONGESTION),
    )

    result, events = run(model, question="이번 토요일 가람궁은 얼마나 붐벼?")

    refused = finished_steps(events)[2]
    assert (refused["status"], refused["inputs"]) == ("refused", {"place_id": 101})
    assert "까지만" in refused["reason"]
    assert "하지 못한 조회" in model.calls[1]["user"] and "까지만" in model.calls[1]["user"]
    assert result.outcome == "answered"


def test_an_answer_with_an_unfetched_citation_gets_one_repair():
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-10-17"),
        answer("달맞이 숲길이 가장 조용합니다.", "hanjeok:place/131"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", CONGESTION),
    )

    result, events = run(model, question="이번 토요일 가람궁은 얼마나 붐벼?")

    assert result.outcome == "answered"
    assert dict(events)["answer"]["text"] == "10월 17일 가람궁은 매우혼잡 예보입니다."
    assert "달맞이 숲길이 가장 조용합니다" not in repr(events), "the refused draft is never shown"
    repair = model.calls[2]
    assert "직전 답이 받아들여지지 않았습니다" in repair["user"]
    assert repair["schema"]["properties"]["action"]["enum"] == ["answer"], (
        "a repair cannot start new lookups"
    )


def test_two_unverifiable_answers_end_the_question_without_showing_either():
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-10-17"),
        answer("첫 번째 초안", "hanjeok:place/999"),
        answer("두 번째 초안"),
    )

    result, events = run(model)

    assert (result.outcome, result.cause) == ("failed", "invalid_citations")
    assert names(events)[-1] == "stopped"
    assert "answer" not in names(events)
    assert "초안" not in repr(events)
    assert result.model_calls == 3


def test_after_three_lookups_the_model_can_only_answer():
    model = ScriptedModel(
        *LOOK_BOTH,
        action("events", place_id=101, date="2026-10-17"),
        GOOD,
    )

    result, _ = run(model)

    assert result.outcome == "answered"
    assert [len(c["schema"]["properties"]["action"]["enum"]) > 1 for c in model.calls] == [
        True,
        True,
        True,
        False,
    ]
    assert "조회는 더 할 수 없습니다" in model.calls[MAX_LOOKUP_ROUNDS]["user"]
    assert result.partial is False, "using the rounds is not running out of time"


def test_running_short_of_time_withdraws_the_lookups_and_marks_the_answer_partial():
    clock = Clock()

    class Slow(ScriptedModel):
        def decide(self, *args, **kwargs):
            clock.now += 26
            return super().decide(*args, **kwargs)

    model = Slow(*LOOK_BOTH, GOOD)

    result, events = run(model, clock=clock)

    assert result.outcome == "answered"
    assert dict(events)["answer"]["partial"] is True
    assert model.calls[2]["schema"]["properties"]["action"]["enum"] == ["answer"]
    assert 0 < model.calls[2]["timeout"] <= 8


def test_no_time_left_at_all_is_budget_exhausted():
    clock = Clock()

    class VerySlow(ScriptedModel):
        def decide(self, *args, **kwargs):
            clock.now += 61
            return super().decide(*args, **kwargs)

    result, events = run(
        VerySlow(action("congestion", place_id=101, date="2026-10-17")), clock=clock
    )

    assert (result.outcome, result.cause) == ("failed", "budget_exhausted")
    assert dict(events)["stopped"]["message"]


def test_hanjeok_unreachable_with_nothing_live_fetched_stops_instead_of_guessing():
    class Down(LiveClient):
        def __init__(self) -> None:
            pass

        def today(self) -> date:
            return TODAY

        def congestion(self, place_id, day):
            raise LiveError("service_unreachable")

    result, events = run(
        ScriptedModel(action("congestion", place_id=101, date="2026-10-17")), live=Down()
    )

    assert (result.outcome, result.cause) == ("failed", "service_unreachable")
    assert finished_steps(events)[-1]["status"] == "failed"
    assert "answer" not in names(events)


def test_the_model_being_unavailable_is_a_failure_with_no_provider_text():
    result, events = run(ScriptedModel(model_down("authentication")))

    stopped = dict(events)["stopped"]
    assert (result.outcome, result.cause) == ("failed", "model_failed")
    assert "authentication" not in stopped["message"]


def test_a_declined_question_spends_no_model_call():
    model = ScriptedModel()

    result, events = run(model, "가람궁 입장료는 얼마야?")

    assert (result.outcome, result.cause) == ("declined", "unsupported_topic")
    assert names(events) == ["step", "stopped"]
    assert events[0][1]["status"] == "refused"
    assert model.calls == []


def test_an_ambiguous_name_asks_the_visitor_and_spends_no_model_call():
    model = ScriptedModel()

    result, events = run(model, "은행나무길은 토요일에 붐벼?")

    assert result.outcome == "ask_user"
    assert result.candidates == (140, 141)
    assert names(events) == ["step", "ask_user"]
    assert [c["place_id"] for c in events[-1][1]["candidates"]] == [140, 141]
    assert model.calls == []


def test_choosing_a_candidate_resumes_the_same_question():
    model = ScriptedModel(
        action("congestion", place_id=141, date="2026-10-17"),
        answer(
            "은행나무길(솔내구)은 혼잡 데이터가 없어 알 수 없습니다.",
            "hanjeok:congestion/141@2026-10-17",
        ),
    )

    result, events = run(model, "은행나무길은 토요일에 붐벼?", choice=141)

    assert result.outcome == "answered"
    assert result.place_ids == (141,)
    assert finished_steps(events)[2]["status"] == "no_data"


def test_an_answer_with_nothing_fetched_is_no_grounds_and_is_not_shown():
    model = ScriptedModel(action("search_places", text="zzzz"), answer("아무 곳이나 가세요."))

    result, events = run(model, "조용한 곳 추천해 줘")

    assert (result.outcome, result.cause) == ("no_grounds", "no_grounds")
    assert "아무 곳이나" not in repr(events)


def test_a_follow_up_takes_its_place_and_date_from_the_earlier_question():
    turns = (Turn(QUESTION, (101,), ("2026-10-17",)),)
    model = ScriptedModel(
        action("events", place_id=101, date="2026-10-17"),
        answer("가람궁 달빛 야행이 열립니다.", "hanjeok:events/101@2026-10-17"),
    )

    result, _ = run(model, "거기 그날 행사 있어?", turns=turns)

    assert result.outcome == "answered"
    assert (result.place_ids, result.dates) == ((101,), ("2026-10-17",))
    assert "2026-10-17" in model.calls[0]["user"]


def test_the_two_strategies_show_the_model_the_same_thing_except_the_offered_lookups():
    reply = answer("가람궁은 한빛시 가람구의 옛 궁궐입니다.", "hanjeok:place/101")
    graph_model, vector_model = ScriptedModel(reply), ScriptedModel(reply)
    run(graph_model, question="가람궁은 어떤 곳이야?", strategy="graph")
    run(vector_model, question="가람궁은 어떤 곳이야?", strategy="vector")

    graph_call, vector_call = graph_model.calls[0], vector_model.calls[0]
    assert graph_call["system"] == vector_call["system"] == SYSTEM
    differing = set(graph_call["user"].splitlines()) ^ set(vector_call["user"].splitlines())
    assert len(differing) == 1 and next(iter(differing)).startswith("- related_places(")
    graph_actions = set(graph_call["schema"]["properties"]["action"]["enum"])
    vector_actions = set(vector_call["schema"]["properties"]["action"]["enum"])
    assert graph_actions - vector_actions == {"related_places"}
    assert vector_actions <= graph_actions


def test_the_prompt_never_shows_the_model_a_raw_grade_token():
    model = ScriptedModel(*LOOK_BOTH, GOOD)
    run(model)

    shown = "\n".join(call["user"] for call in model.calls)
    assert "매우혼잡" in shown
    assert not any(token in shown for token in ("VERY_CROWDED", "RELAXED", "NORMAL", "CROWDED"))


def test_internal_place_ids_are_removed_from_the_answer_text():
    reply = answer(
        "솔내 한옥마을(place_id 118)을 안내합니다. 달맞이 숲길, place_id 131 도 있습니다.",
        ALTERNATIVES,
    )

    _, events = run(ScriptedModel(action("alternatives", place_id=101, date="2026-10-17"), reply))

    assert dict(events)["answer"]["text"] == "솔내 한옥마을을 안내합니다. 달맞이 숲길 도 있습니다."


def test_the_kind_of_model_failure_and_gate_refusals_are_kept_for_the_record():
    failed, _ = run(ScriptedModel(model_down("rate_limit")))
    refused, _ = run(ScriptedModel(answer("초안", "hanjeok:place/999"), answer("초안")))

    assert failed.model_failure == "rate_limit"
    assert len(refused.rejections) == 2 and "조회한 id 가 아닙니다" in refused.rejections[0]


# ---- pausing for the visitor, and what a visit remembers ----

AMBIGUOUS = "은행나무길은 토요일에 붐벼?"


def agent_on(checkpointer, *replies) -> Agent:
    return Agent(
        ScriptedModel(*replies),
        ExportPlaces(),
        FakePolicy(),
        replay_live(),
        clock=Clock(),
        checkpointer=checkpointer,
    )


def test_an_ambiguous_name_pauses_the_graph_and_the_choice_resumes_it():
    from langgraph.checkpoint.memory import InMemorySaver

    saver = InMemorySaver()
    first = agent_on(saver)

    asked = list(first.stream(AMBIGUOUS, thread_id="visit-1", today=TODAY))

    assert [name for name, _ in asked] == ["step", "ask_user"]
    assert first.result.outcome == "ask_user"
    assert [c["place_id"] for c in first.pending("visit-1")] == [140, 141]

    # A different instance, as a second HTTP request would be.
    second = agent_on(
        saver,
        action("congestion", place_id=141, date="2026-10-17"),
        answer(
            "은행나무길(솔내구)은 혼잡 데이터가 없어 알 수 없습니다.",
            "hanjeok:congestion/141@2026-10-17",
        ),
    )
    resumed = list(second.stream(thread_id="visit-1", resume=141))

    assert [name for name, _ in resumed][-3:] == ["answer", "path", "done"]
    assert second.result.outcome == "answered"
    assert second.result.place_ids == (141,)
    assert second.pending("visit-1") is None
    scope_steps = [d for n, d in resumed if n == "step" and d["kind"] == "scope"]
    assert len(scope_steps) == 1 and "장소 1곳" in scope_steps[0]["summary"]


def test_nothing_is_pending_for_a_visit_that_was_never_asked_to_choose():
    assert agent_on(None).pending("nobody") is None


def test_a_new_question_replaces_a_paused_one():
    from langgraph.checkpoint.memory import InMemorySaver

    saver = InMemorySaver()
    list(agent_on(saver).stream(AMBIGUOUS, thread_id="v", today=TODAY))

    fresh = agent_on(saver, answer("가람궁은 한빛시 가람구의 옛 궁궐입니다.", "hanjeok:place/101"))
    events = list(fresh.stream("가람궁 어때?", thread_id="v", today=TODAY))

    assert events[-1][0] == "done"
    assert fresh.pending("v") is None


def test_a_visit_remembers_what_was_asked_about_on_its_thread():
    from langgraph.checkpoint.memory import InMemorySaver

    saver = InMemorySaver()
    list(agent_on(saver, *LOOK_BOTH, GOOD).stream(QUESTION, thread_id="v", today=TODAY))

    follow_up = agent_on(
        saver,
        action("events", place_id=101, date="2026-10-17"),
        answer("가람궁 달빛 야행이 열립니다.", "hanjeok:events/101@2026-10-17"),
    )
    list(follow_up.stream("거기 그날 행사 있어?", thread_id="v", today=TODAY))

    assert follow_up.result.outcome == "answered"
    assert (follow_up.result.place_ids, follow_up.result.dates) == ((101,), ("2026-10-17",))
    remembered = follow_up.graph.get_state(follow_up._config("v")).values["turns"]
    assert [t["question"] for t in remembered] == [QUESTION, "거기 그날 행사 있어?"]
    assert "answer" not in remembered[0], "what was answered is not kept as context"


def test_another_visit_does_not_see_those_questions():
    from langgraph.checkpoint.memory import InMemorySaver

    saver = InMemorySaver()
    list(agent_on(saver, *LOOK_BOTH, GOOD).stream(QUESTION, thread_id="mine", today=TODAY))

    other = agent_on(saver, action("search_places", text="zzzz"), answer("없음"))
    list(other.stream("거기 그날 행사 있어?", thread_id="theirs", today=TODAY))

    assert other.result.place_ids == ()


def test_a_question_that_did_not_end_in_an_answer_is_not_remembered():
    from langgraph.checkpoint.memory import InMemorySaver

    saver = InMemorySaver()
    declined = agent_on(saver)
    list(declined.stream("가람궁 입장료는 얼마야?", thread_id="v", today=TODAY))

    assert declined.graph.get_state(declined._config("v")).values.get("turns", []) == []


def test_tracing_callbacks_see_the_graph_run():
    from langchain_core.callbacks import BaseCallbackHandler

    class Seen(BaseCallbackHandler):
        def __init__(self) -> None:
            self.names: list[str] = []

        def on_chain_start(self, serialized, inputs, *, name=None, **kwargs):
            self.names.append(name or "")

    seen = Seen()
    agent = Agent(
        ScriptedModel(*LOOK_BOTH, GOOD),
        ExportPlaces(),
        FakePolicy(),
        replay_live(),
        clock=Clock(),
        callbacks=[seen],
    )
    agent.ask(QUESTION, lambda *_: None, today=TODAY)

    assert {"scope", "act", "verify"} <= set(seen.names)


def test_crowding_said_of_an_unchecked_place_is_sent_back_once():
    model = ScriptedModel(
        action("related_places", place_id=101),
        answer("달맞이 숲길은 오늘 한적합니다.", "hanjeok:related/101"),
        answer(
            "가람궁과 이어진 곳은 솔내 한옥마을, 물빛 서원, 달맞이 숲길입니다.",
            "hanjeok:related/101",
        ),
    )

    result, events = run(model, "가람궁과 이어진 곳 알려줘")

    assert result.outcome == "answered"
    assert (
        "달맞이 숲길" in model.calls[-1]["user"]
        and "예보를 조회하지 않은" in model.calls[-1]["user"]
    )
    assert "오늘 한적합니다" not in repr(events)


def test_an_invented_order_reason_twice_is_not_shown():
    model = ScriptedModel(
        action("alternatives", place_id=101, date="2026-10-17"),
        answer("가까운 순으로 솔내 한옥마을, 물빛 서원입니다.", ALTERNATIVES),
        answer("거리순으로 솔내 한옥마을입니다.", ALTERNATIVES),
    )

    result, events = run(model)

    assert (result.outcome, result.cause) == ("failed", "invalid_citations")
    assert "answer" not in names(events)


def test_a_date_from_the_screen_is_labelled_as_such_for_the_model():
    # Labelled "read from the question", a date the question never named was
    # taken for a mistake on the deployed service, and today was looked up.
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", "hanjeok:congestion/101@2026-10-17"),
    )

    run(model, "여기 붐벼?", context={"place_id": 101, "date": "2026-10-17"})

    assert "방문자가 보고 있던 화면의 날짜: 2026-10-17" in model.calls[0]["user"]
    assert "질문에서 읽은 날짜" not in model.calls[0]["user"]


def test_a_lookup_for_another_day_than_the_screens_is_refused():
    # On the deployed service the model looked up today despite the label.
    model = ScriptedModel(
        action("congestion", place_id=101, date=TODAY.isoformat()),
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", "hanjeok:congestion/101@2026-10-17"),
    )

    result, events = run(model, "여기 붐벼?", context={"place_id": 101, "date": "2026-10-17"})

    assert result.outcome == "answered"
    assert "이 질문의 날짜는 2026-10-17입니다" in model.calls[1]["user"]


def test_a_screens_place_the_guide_does_not_know_stops_instead_of_wandering():
    # Seen live: unknown to the graph, the place was dropped and the model
    # searched the question's words, landing on "오늘은 카트레이싱".
    model = ScriptedModel()

    result, events = run(model, "이날 붐벼요?", context={"place_id": 999999, "date": "2026-10-17"})

    assert (result.outcome, result.cause) == ("no_grounds", "no_grounds")
    assert "알지 못하는 곳" in events[-1][1]["message"]
    assert model.calls == []


def test_the_related_places_limit_is_offered_as_a_closed_list():
    # As a bare integer the hosted model wrote "limit": 1000… until the output
    # limit, on all four multi-place questions of the real-data run.
    limit = _schema(("related_places", "answer"))["properties"]["limit"]

    assert limit["enum"] == [*range(1, 11), None]


def test_only_the_screens_date_can_be_written_into_a_lookup():
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", "hanjeok:congestion/101@2026-10-17"),
    )

    run(model, "여기 붐벼?", context={"place_id": 101, "date": "2026-10-17"})

    assert model.calls[0]["schema"]["properties"]["date"]["enum"] == ["2026-10-17", None]
    assert "enum" not in _schema(("congestion", "answer"))["properties"]["date"]


def test_citation_ids_copied_into_the_sentence_are_removed():
    # Observed in production (2026-11-26): "…나타났습니다. [hanjeok:congestion/…]".
    # The citations field carries the id; in the sentence a visitor cannot read it.
    copied = answer(
        f"10월 17일 가람궁은 매우혼잡 예보입니다 [{CONGESTION}]. "
        f"한적이 정한 순서로 솔내 한옥마을, 물빛 서원, 달맞이 숲길이 대안입니다.[{ALTERNATIVES}] "
        "[wiki:concepts/alternative-scoring.md]",
        CONGESTION,
        ALTERNATIVES,
        "wiki:concepts/alternative-scoring.md",
    )
    result, events = run(ScriptedModel(*LOOK_BOTH, copied))

    text = dict(events)["answer"]["text"]
    assert "hanjeok:" not in text and "wiki:" not in text and "[" not in text
    assert text == (
        "10월 17일 가람궁은 매우혼잡 예보입니다. "
        "한적이 정한 순서로 솔내 한옥마을, 물빛 서원, 달맞이 숲길이 대안입니다."
    )
    assert result.answer == text


def test_system_forbids_the_words_hanjeok_never_shows():
    # Hanjeok's screens never say these (its AGENTS.md); the answers are shown there as written.
    for word in ("추천", "인기", "명소", "명당", "실시간"):
        assert f"'{word}'" in SYSTEM


EVENTS = "hanjeok:events/101@2026-10-17"
SCREEN = {"place_id": 101, "date": "2026-10-17"}


@pytest.mark.parametrize("first", [
    # Seen in production (2026-11-26): the model answered from the place
    # record alone, or searched the question's words, and never looked up events.
    answer("현재 조회된 정보에는 행사 일정이 없습니다.", "hanjeok:place/101"),
    action("search_places", query="가람궁 근처 행사", region_code="11110"),
])
def test_an_events_question_about_the_screens_place_looks_up_its_events(first):
    model = ScriptedModel(first, answer("10월 17일 가람궁에 한적에 등록된 행사가 없습니다.", EVENTS))

    result, events = run(model, "근처에서 열리는 행사 있어요?", context=SCREEN)

    assert result.outcome == "answered"
    assert EVENTS in result.citations
    kinds = [s["kind"] for s in finished_steps(events)]
    assert "events" in kinds
    assert "search_places" not in kinds


def test_once_events_are_fetched_the_models_next_choice_is_kept():
    model = ScriptedModel(
        action("events", place_id=101, date="2026-10-17"),
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보이고 등록된 행사는 없습니다.", EVENTS, CONGESTION),
    )

    result, events = run(model, "이날 행사 있어요? 붐비나요?", context=SCREEN)

    assert result.outcome == "answered"
    assert [s["kind"] for s in finished_steps(events)][2:] == ["events", "congestion"]


def test_a_question_without_events_words_is_not_sent_to_events():
    model = ScriptedModel(
        action("congestion", place_id=101, date="2026-10-17"),
        answer("10월 17일 가람궁은 매우혼잡 예보입니다.", CONGESTION),
    )

    _, events = run(model, "여기 붐벼?", context=SCREEN)

    assert not any(s["kind"] == "events" for s in finished_steps(events))
