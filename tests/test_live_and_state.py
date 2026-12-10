"""Tests for live feeds, saved engine state and personal baselines (made-up data only)."""
from datetime import date, datetime, timedelta

from annalyseos.adaptive_engine import AdaptiveLearningEngine, Event, PersonalBaseline
from annalyseos.live_feeds import canvas_events, guess_type, parse_ics
from annalyseos.state_store import StateStore
from annalyseos.supporter import RecallItem

ICS = """BEGIN:VCALENDAR
BEGIN:VEVENT
DTSTART;VALUE=DATE:20270120
SUMMARY:Module 2 Quiz [IST 2283 Natural Language
  Processing]
END:VEVENT
BEGIN:VEVENT
DTSTART:20270115T235900Z
SUMMARY:Lab 1: Azure Portal Tour [IST 2144 Azure Fundamentals]
END:VEVENT
BEGIN:VEVENT
SUMMARY:No date here
END:VEVENT
END:VCALENDAR
"""


def test_parse_ics_reads_canvas_feed():
    items = parse_ics(ICS)
    assert [i["title"] for i in items] == ["Lab 1: Azure Portal Tour", "Module 2 Quiz"]
    assert items[0]["course"] == "IST 2144 Azure Fundamentals"
    assert items[1]["course"] == "IST 2283 Natural Language Processing"   # folded line joined
    assert items[0]["due"] == date(2027, 1, 15) and items[0]["type"] == "lab"


def test_guess_type():
    assert guess_type("Final Exam") == "test"
    assert guess_type("Discussion: ethics") == "discussion"
    assert guess_type("Reading response") == "homework"


def test_canvas_submissions_become_events():
    subs = [
        {"missing": True, "workflow_state": "unsubmitted", "score": None,
         "assignment": {"name": "Lab 3", "due_at": "2027-01-10T05:59:00Z", "points_possible": 50}},
        {"late": True, "workflow_state": "graded", "score": 40,
         "assignment": {"name": "Quiz 1", "due_at": "2027-01-08T05:59:00Z", "points_possible": 50}},
        {"workflow_state": "graded", "score": 9,
         "assignment": {"name": "Discussion 1", "due_at": "2027-01-05T05:59:00Z", "points_possible": 10}},
        {"workflow_state": "unsubmitted",
         "assignment": {"name": "Future Lab", "due_at": "2027-02-01T05:59:00Z", "points_possible": 50}},
        {"assignment": {"name": "No due date"}},
    ]
    ev = canvas_events(subs, "IST 2144", today=date(2027, 1, 20))
    assert [(e.item, e.outcome) for e in ev] == [
        ("Discussion 1", "on_time"), ("Quiz 1", "late"), ("Lab 3", "missed")]


def test_model_survives_restart(tmp_path):
    db = str(tmp_path / "s.db")
    events = [Event(date(2026, 9, d), "Math", f"Lab {d}", "lab", 10, 0, "missed") for d in (3, 6, 9)]
    eng = AdaptiveLearningEngine().replay(events, date(2026, 9, 1), date(2026, 9, 12))
    StateStore(db).save_model("student-1", eng.model)
    probe = Event(date(2026, 9, 20), "Math", "Lab 20", "lab", 10, None, "missed")
    again = StateStore(db).load_model("student-1")                  # fresh connection = restart
    assert abs(again.predict(probe) - eng.model.predict(probe)) < 1e-9
    assert StateStore(db).load_model("someone-else").predict(probe) == 0.5   # people stay separate


def test_tracker_and_recall_survive_restart(tmp_path):
    db = str(tmp_path / "s.db")
    s = StateStore(db)
    t0 = datetime(2026, 12, 10, 9)
    s.save_response("daughter", t0, t0 + timedelta(minutes=5))
    s.save_recall("person-1", [RecallItem("Who is this?", "Maya", "Your niece.", 4, date(2026, 12, 14), 3)])
    s2 = StateStore(db)
    assert s2.load_tracker().typical_minutes("daughter") == 5
    item = s2.load_recall("person-1")[0]
    assert (item.answer, item.interval_days, item.due, item.streak) == ("Maya", 4, date(2026, 12, 14), 3)


def test_baseline_outcomes_saved(tmp_path):
    s = StateStore(str(tmp_path / "s.db"))
    s.add_outcome("p", date(2026, 9, 1), True)
    s.add_outcome("p", date(2026, 9, 2), False)
    assert s.outcomes("p") == [(date(2026, 9, 1), True), (date(2026, 9, 2), False)]


def test_personal_baseline_alerts_on_change_not_on_normal():
    steady = PersonalBaseline()
    for missed in [False] * 8:
        steady.add(missed)
    assert steady.is_drift([True, True, False])           # usually on time: 2 misses is a change
    mostly_fine = PersonalBaseline()
    for missed in [False, False, False, False, True, False, False, False, False, False]:
        mostly_fine.add(missed)
    assert not mostly_fine.is_drift([True, False, False])  # one typical slip: no new alarm
    struggling = PersonalBaseline()
    for missed in [True, False] * 4:
        struggling.add(missed)
    assert struggling.is_drift([True, False])             # struggling is never "normal"
    assert PersonalBaseline().is_drift([True])            # not enough history: default rule


def test_engine_uses_baseline_for_streak_rule():
    on_time = [Event(date(2026, 9, d), "Math", f"HW {d}", "homework", 10, 10, "on_time") for d in range(1, 9)]
    slip = [Event(date(2026, 9, d), "Math", f"Lab {d}", "lab", 10, 0, "missed") for d in (10, 12)]
    eng = AdaptiveLearningEngine(baseline=PersonalBaseline()).replay(on_time + slip, date(2026, 9, 1),
                                                                     date(2026, 9, 20))
    assert any(s.rule == "R1 Missed streak" for s in eng.suggestions)
