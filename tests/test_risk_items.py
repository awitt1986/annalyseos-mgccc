"""Tests for R8 Big item at risk and R9 Plan it early (made-up data only)."""
from datetime import date

from annalyseos.adaptive_engine import Event
from annalyseos.risk_items import (big_item_alerts, is_in_person, plan_ahead_alerts,
                                   replay_high_stakes)

TODAY = date(2027, 2, 1)


def miss(d, course="Stats", item="Lab 2"):
    return Event(d, course, item, "lab", 20, 0, "missed")


def test_in_person_detection():
    assert is_in_person("PROCTORED TEST: Module 4")
    assert is_in_person("Midterm (on campus)")
    assert not is_in_person("Test 1 - Requires Respondus LockDown Browser + Webcam")
    assert not is_in_person("Module 3 Quiz")


def test_test_after_recent_slip_is_protected():
    cal = [{"due": date(2027, 2, 5), "course": "Stats", "title": "Test: Chapters 1-3"}]
    s = big_item_alerts(cal, [miss(date(2027, 1, 25))], TODAY)
    assert len(s) == 1 and s[0].rule == "R8 Big item at risk" and "Lab 2" in s[0].message


def test_no_alert_without_recent_slip_or_for_non_tests():
    cal = [{"due": date(2027, 2, 5), "course": "Stats", "title": "Test: Chapters 1-3"},
           {"due": date(2027, 2, 5), "course": "Stats", "title": "Lab 3"}]
    assert big_item_alerts(cal, [miss(date(2027, 1, 1))], TODAY) == []          # slip too old
    assert big_item_alerts(cal, [miss(date(2027, 1, 30), course="Art")], TODAY) == []  # other course
    assert len(big_item_alerts(cal, [miss(date(2027, 1, 30))], TODAY)) == 1     # only the test


def test_in_person_test_gets_14_day_heads_up():
    cal = [{"due": date(2027, 2, 15), "course": "SQL", "title": "PROCTORED TEST 2"}]
    assert plan_ahead_alerts(cal, TODAY)[0].rule == "R9 Plan it early"
    assert plan_ahead_alerts(cal, date(2027, 2, 2)) == []                        # only once


def test_replay_never_peeks_at_future_outcomes():
    cal = [{"due": date(2027, 2, 10), "course": "Stats", "title": "Test 2"}]
    hist = [miss(date(2027, 2, 6))]           # slip happens after the 7-day window opens
    alerts = replay_high_stakes(cal, hist, date(2027, 2, 1), date(2027, 2, 9))
    assert [a.day for a in alerts] == [date(2027, 2, 7)]     # first day the slip is known
