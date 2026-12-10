"""
AnnalyseOS — High-stakes item rules (R8, R9)
Author: Annalyse Crane

Found in a real semester's gradebooks: weekly work was mostly fine, but in two
courses a single missed 100-point test was the difference between a C and a B,
and proctored tests taken at an assessment center scored ~35 points lower than
the same student's online tests (scheduling and transportation, not knowledge).

  R8 Big item at risk   - a test is coming up in the next 7 days AND something in
                          that course slipped in the last 14 days -> protect it now
  R9 Plan it early      - proctored / in-person items get a 14-day heads-up to book
                          the testing center and arrange a ride
"""
from __future__ import annotations

from datetime import date, timedelta

from .adaptive_engine import Event, Suggestion
from .live_feeds import guess_type

IN_PERSON_WORDS = ("proctored", "assessment center", "testing center", "in person", "in-person",
                   "on campus", "on-campus")


def is_in_person(title: str) -> bool:
    t = title.lower()
    # LockDown Browser + webcam tests are taken at home, so they don't count
    return any(w in t for w in IN_PERSON_WORDS) and "webcam" not in t


def big_item_alerts(calendar: list[dict], history: list[Event], today: date,
                    lookahead_days=7, slip_window_days=14) -> list[Suggestion]:
    out = []
    for item in calendar:
        days = (item["due"] - today).days
        if not (0 < days <= lookahead_days):
            continue
        if (item.get("type") or guess_type(item["title"])) != "test":
            continue
        slips = [e for e in history if e.course == item["course"] and e.missed
                 and 0 <= (today - e.due).days <= slip_window_days]
        if not slips:
            continue
        out.append(Suggestion(
            today, "R8 Big item at risk", item["course"],
            f"'{item['title']}' is due {item['due']:%a %b %d}, and {len(slips)} item(s) in "
            f"{item['course']} slipped in the last two weeks ({slips[-1].item}). Tests decide "
            "letter grades: block study time now and do this one first, before catch-up work.",
            "auto", float(item.get("points") or 100), "test ahead + recent slip"))
    return out


def plan_ahead_alerts(calendar: list[dict], today: date, lead_days=14) -> list[Suggestion]:
    out = []
    for item in calendar:
        if is_in_person(item["title"]) and (item["due"] - today).days == lead_days:
            out.append(Suggestion(
                today, "R9 Plan it early", item["course"],
                f"'{item['title']}' is due {item['due']:%a %b %d} and must be taken in person. "
                "Book the testing center this week and arrange a ride (or ask about a "
                "remote proctoring option) so it doesn't slip.",
                "student", float(item.get("points") or 100), "in-person item"))
    return out


def replay_high_stakes(calendar: list[dict], history: list[Event], start: date, end: date):
    """Day-by-day: the engine only sees outcomes after their due date."""
    out, day = [], start
    while day <= end:
        seen = [e for e in history if e.due < day]
        out += big_item_alerts(calendar, seen, day)
        out += plan_ahead_alerts(calendar, day)
        day += timedelta(days=1)
    # one R8 per test
    uniq, keys = [], set()
    for s in out:
        k = (s.rule, s.message.split("'")[1])
        if k not in keys:
            keys.add(k)
            uniq.append(s)
    return uniq
