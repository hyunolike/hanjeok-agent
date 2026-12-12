import pytest
from tests.guide_fakes import TODAY, ExportPlaces, FakePolicy, replay_live

from guide.lookups import Lookups
from guide.research_claims import unsupported_forecast


@pytest.mark.parametrize(
    "topic",
    ["혼잡 예보는", "혼잡 등급은", "혼잡 예보:", "혼잡 등급:", "혼잡 예보：", "혼잡 등급："],
)
@pytest.mark.parametrize("grade,unsupported", [("매우혼잡", False), ("보통", True)])
def test_forecast_topic_is_not_a_second_grade_but_actual_grade_still_matches(
    topic, grade, unsupported
):
    lookups = Lookups(ExportPlaces(), FakePolicy(), replay_live(), today=TODAY, strategy="graph")
    lookups.add_place(lookups.places.detail(101))
    assert lookups.run("congestion", {"place_id": 101, "date": "2026-10-17"}).status == "ok"
    source = "hanjeok:congestion/101@2026-10-17"
    assert (
        unsupported_forecast(
            f"가람궁 2026-10-17 {topic} {grade}입니다.", (source,), lookups, ("2026-10-17",)
        )
        is unsupported
    )
