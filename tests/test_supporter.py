"""Tests for the Supporter Role (made-up data only)."""
from datetime import date

import pytest

from annalyseos.supporter import (RecallItem, RecallPractice, build_digest, get_profile,
                                  route_signal, where_was_i)

TODAY = date(2026, 12, 10)


def test_unknown_supporter_type_is_rejected():
    with pytest.raises(ValueError):
        get_profile("landlord")


@pytest.mark.parametrize("kind,teacher,caregiver", [
    ("exam_locks_soon", "now", "private"),
    ("missed_item", "digest", "private"),
    ("missed_medication", "private", "now"),
    ("routine_skipped", "private", "digest"),
    ("journal", "private", "private"),
    ("mood_note", "private", "private"),
])
def test_same_signal_routes_by_supporter(kind, teacher, caregiver):
    s = {"kind": kind}
    assert route_signal(s, get_profile("teacher")) == teacher
    assert route_signal(s, get_profile("caregiver")) == caregiver


def test_digest_combines_and_puts_wins_first():
    p = get_profile("teacher")
    sigs = [{"kind": "missed_item", "detail": "Lab 3"}, {"kind": "missed_item", "detail": "Quiz 2"},
            {"kind": "win", "detail": "SAS exam passed"}, {"kind": "journal", "detail": "secret"},
            {"kind": "exam_locks_soon", "detail": "Final"}]
    text = build_digest(sigs, p)
    lines = text.splitlines()
    assert lines[0].startswith("Wins")
    assert "2 item(s) slipped" in text
    assert "secret" not in text and "Final" not in text   # private and urgent stay out


def test_empty_digest_is_calm():
    assert "Nothing needs your attention" in build_digest([], get_profile("caregiver"))


def test_where_was_i_changes_tone():
    state = {"place": "home", "last_activity": "eating lunch", "next": "a walk with Sam",
             "who_to_call": "Jordan", "days_away": 12}
    care = where_was_i(state, get_profile("caregiver"), TODAY)
    assert care[0] == "Today is Thursday, December 10, 2026."
    assert any("call Jordan" in line for line in care)
    student = where_was_i({"days_away": 12, "next": "Module 7 quiz"}, get_profile("teacher"), TODAY)
    assert student[0].startswith("Welcome back after 12 days")


def test_recall_spacing_grows_and_resets_kindly():
    item = RecallItem("Who is this?", "Maya", "Your niece, she loves art.", due=TODAY)
    rp = RecallPractice([item])
    assert rp.due_today(TODAY) == [item]
    rp.record(item, True, TODAY)              # first success: keep 1 day
    rp.record(item, True, TODAY)              # then 2
    rp.record(item, True, TODAY)              # then 4
    assert item.interval_days == 4
    msg = rp.record(item, False, TODAY)
    assert item.interval_days == 1 and "That's okay" in msg and "Maya" in msg


def test_hint_success_does_not_jump_ahead():
    item = RecallItem("Your street?", "Oak Lane", "It starts with O.", interval_days=4, streak=2, due=TODAY)
    RecallPractice([item]).record(item, True, TODAY, used_hint=True)
    assert item.interval_days == 4


def test_trend_is_not_a_score():
    rp = RecallPractice([RecallItem("a", "b", "c", streak=3), RecallItem("d", "e", "f")])
    assert rp.trend() == "1 of 2 practice items are steady"


# --- automation and response time ---------------------------------------
from datetime import datetime, timedelta  # noqa: E402

from annalyseos.supporter import AlertQueue, ResponseTracker  # noqa: E402

T0 = datetime(2026, 12, 10, 9, 0)


def tracker_with_history():
    t = ResponseTracker()
    t.record("daughter", T0, T0 + timedelta(minutes=4))
    t.record("daughter", T0, T0 + timedelta(minutes=6))
    t.record("neighbor", T0, T0 + timedelta(minutes=40))
    return t


def test_tracker_learns_fastest_and_best_hour():
    t = tracker_with_history()
    assert t.fastest(["neighbor", "daughter", "new person"]) == "daughter"
    assert t.typical_minutes("daughter") == 5
    assert t.best_digest_hour("daughter") == 9
    assert t.best_digest_hour("nobody") == 8


def test_urgent_goes_to_fastest_and_escalates_if_unanswered():
    q = AlertQueue(get_profile("caregiver"), ["neighbor", "daughter"], tracker_with_history())
    assert q.ingest({"kind": "missed_medication"}, T0) == "now"
    assert q.open[0].sent_to == "daughter"
    assert q.tick(T0 + timedelta(minutes=20)) == []
    assert q.tick(T0 + timedelta(minutes=31)) == ["09:31 escalated missed_medication to neighbor"]
    assert q.tick(T0 + timedelta(minutes=60)) == []        # escalates only once


def test_later_signal_cancels_false_alarm():
    q = AlertQueue(get_profile("caregiver"), ["daughter", "neighbor"], tracker_with_history())
    q.ingest({"kind": "missed_medication"}, T0)
    assert q.ingest({"kind": "medication_taken"}, T0 + timedelta(minutes=10)) == "resolved"
    assert q.tick(T0 + timedelta(minutes=45)) == []


def test_duplicates_are_merged():
    q = AlertQueue(get_profile("caregiver"), ["daughter"], ResponseTracker())
    q.ingest({"kind": "no_check_in"}, T0)
    assert q.ingest({"kind": "no_check_in"}, T0 + timedelta(minutes=5)) == "duplicate"
    assert len(q.open) == 1


def test_acknowledgement_teaches_the_tracker():
    t = ResponseTracker()
    q = AlertQueue(get_profile("teacher"), ["instructor"], t)
    q.ingest({"kind": "blocked_access"}, T0)
    q.acknowledge("blocked_access", T0 + timedelta(hours=3))
    assert t.typical_minutes("instructor") == 180
    assert q.tick(T0 + timedelta(days=2)) == []            # acknowledged: no escalation


def test_non_urgent_signals_skip_the_queue():
    q = AlertQueue(get_profile("teacher"), ["instructor"], ResponseTracker())
    assert q.ingest({"kind": "missed_item"}, T0) == "digest"
    assert q.ingest({"kind": "journal"}, T0) == "private"
    assert q.open == []
