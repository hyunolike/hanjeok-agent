"""Conservative date/place/grade checks for the research comparison path.

Research answers must state one named place and one date per graded sentence.
This is a deterministic source check, not a general factuality or prose judge.
"""

from __future__ import annotations

import re

from guide import citations as cite
from guide.live import Alternatives, Congestion
from guide.lookups import GRADE_KO
from guide.scope import find_names

REPAIR = (
    "혼잡 예보는 문장마다 장소명, YYYY-MM-DD 날짜, 조회한 정확한 등급 하나를 함께 쓰세요. "
    "조회하고 인용한 레코드의 장소·날짜·등급과 일치해야 합니다. "
    "확인하지 못한 날짜는 알 수 없다고만 쓰세요. "
    "각 장소와 날짜의 예보 문장만 쓰고, '두 날짜 모두 같다'처럼 장소나 날짜를 생략한 "
    "별도 요약 문장은 덧붙이지 마세요."
)
_GRADES = re.compile(r"매우\s*혼잡|여유|보통|혼잡")
_QUALITATIVE = re.compile(r"한적(?:하|한|할|해|합)|조용|한산|붐비|붐빌|붐벼|사람이\s*(?:많|적|없)")


def unsupported_forecast(answer: str, citations: tuple[str, ...], lookups, dates) -> bool:
    """Reject unanchored or contradicted crowding statements conservatively."""
    facts = []
    for (kind, pid, day), value in lookups._live_cache.items():
        source = cite.congestion(pid, day) if kind == "congestion" else cite.alternatives(pid, day)
        if source not in citations:
            continue
        if isinstance(value, Congestion) and value.has_data:
            facts.append((pid, day, GRADE_KO[value.grade]))
            facts.extend((pid, item.date, GRADE_KO[item.grade]) for item in value.better_dates)
        elif isinstance(value, Alternatives):
            facts.extend((item.place_id, day, GRADE_KO[item.grade]) for item in value.items)
    for sentence in re.split(r"[.!?。\n]", answer):
        # '혼잡 예보는 매우혼잡' states one grade. The topic's word 혼잡
        # must not be mistaken for a contradictory second grade.
        grade_text = re.sub(r"혼잡\s*(?:예보|등급)\s*(?:은|는|[:：])\s*", "", sentence)
        grades = set(_GRADES.findall(grade_text.replace(" ", "")))
        if not grades and not _QUALITATIVE.search(sentence):
            continue
        if grades <= {"혼잡"} and any(
            word in sentence for word in ("알 수 없", "데이터가 없", "확인할 수 없", "예보하지 않")
        ):
            continue
        names = find_names(sentence, lookups.places.gazetteer())
        if len(names) != 1 or len(grades) != 1:
            return True
        pids = {candidate.place_id for candidate in names[0][1]}
        explicit = set(re.findall(r"\d{4}-\d{2}-\d{2}", sentence))
        if not explicit:
            month_days = re.findall(r"(\d{1,2})월\s*(\d{1,2})일", sentence)
            possible = set(dates) | {day for _, day, _ in facts}
            explicit = {
                day
                for day in possible
                if any(
                    (int(day[5:7]), int(day[8:10])) == (int(month), int(date))
                    for month, date in month_days
                )
            }
        if not explicit and len(set(dates)) == 1:
            explicit = set(dates)
        if len(explicit) != 1 or not any(
            pid in pids and day in explicit and grade in grades for pid, day, grade in facts
        ):
            return True
    return False
