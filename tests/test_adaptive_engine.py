"""Tests for the Adaptive Learning Engine and Instructor Load Guard (made-up data only)."""
from datetime import date

from annalyseos.adaptive_engine import AdaptiveLearningEngine, Event, live_triage
from annalyseos.instructor_side import grading_packet, simulate_outbox


def ev(d, course, item, kind="lab", pts=10, outcome="missed", gates=None):
    return Event(date(2026, 9, d), course, item, kind, pts, 0 if outcome != "on_time" else pts, outcome, gates or [])


def run(events):
    return AdaptiveLearningEngine().replay(events, date(2026, 9, 1), date(2026, 9, 30))


def rules(eng):
    return {s.rule for s in eng.suggestions}


def test_streak_and_recovery_fire():
    eng = run([ev(3, "Math", "Lab 1"), ev(10, "Math", "Lab 2")])
    assert "R1 Missed streak" in rules(eng)
    assert "R5 Recovery queue" in rules(eng)


def test_prerequisite_lock_needs_human_approval():
    eng = run([ev(3, "Art", "Part A", gates=["Part B"]), ev(10, "Art", "Part B")])
    lock = [s for s in eng.suggestions if s.rule == "R2 Prerequisite lock"]
    assert lock and lock[0].approval == "human"


def test_overload_is_a_check_in_not_a_penalty():
    eng = run([ev(7, "A", "x"), ev(8, "B", "y"), ev(9, "C", "z")])
    msg = [s.message for s in eng.suggestions if s.rule == "R3 Overload check-in"]
    assert msg and "not effort" in msg[0]


def test_on_time_work_raises_no_alarms():
    eng = run([ev(d, "Math", f"Lab {d}", outcome="on_time") for d in (3, 10, 17)])
    assert not eng.suggestions


def test_model_predicts_before_due_and_learns():
    eng = run([ev(d, "Math", f"Lab {d}") for d in (3, 6, 9, 12, 15)])
    risks = [p for _, p, _, _ in eng.predictions]
    assert risks[-1] > risks[0]
    assert all(day <= e.due for e, _, _, day in eng.predictions)


def test_live_triage_holds_follow_ups_for_approval():
    rows = [{"do_by": "2026-12-11", "task": "Reply from mentor", "category": "x", "status": "Waiting", "hard_deadline": ""}]
    out = live_triage(rows, date(2026, 12, 10))
    assert out[0]["action"].startswith("Follow up (needs your OK")


def test_outbox_guard_cuts_instructor_email():
    rows = [{"sent_utc": f"2026-11-30T1{i}:00", "kind": "status", "course": "All"} for i in range(6)]
    rows.append({"sent_utc": "2026-11-30T17:00", "kind": "question", "course": "SAS"})
    s = simulate_outbox(rows)
    assert s["emails_actual"] == 7 and s["emails_with_guard"] == 2


def test_grading_packet_skips_small_items():
    p = grading_packet([{"item": "Lecture", "points": 5}, {"item": "Test", "points": 100}])
    assert [i["item"] for i in p["request"]] == ["Test"]
    assert p["points_requested"] == 100
