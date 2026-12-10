"""Tests for R7 Heavy Week Ahead (made-up data only)."""
from datetime import date, timedelta

from annalyseos.load_forecast import heavy_week_alert, replay_forecast, week_start


def week(monday: date, n: int, course="Math", title="Lecture video"):
    return [{"due": monday + timedelta(days=i % 5), "course": course, "title": f"{title} {i}"}
            for i in range(n)]


MON = [date(2027, 1, 18) + timedelta(weeks=k) for k in range(6)]   # Mondays


def test_week_start_is_monday():
    assert week_start(date(2027, 1, 23)) == date(2027, 1, 18)


def test_fixed_line_flags_heavy_week_on_saturday_before():
    items = week(MON[0], 8) + week(MON[1], 22)
    s = heavy_week_alert(items, MON[1] - timedelta(days=2))          # Saturday before
    assert s and s.rule == "R7 Heavy week ahead" and "22 items" in s.message


def test_light_week_is_quiet():
    items = week(MON[0], 8) + week(MON[1], 9)
    assert heavy_week_alert(items, MON[1] - timedelta(days=2)) is None


def test_jump_above_personal_usual_is_flagged():
    items = week(MON[0], 6) + week(MON[1], 6) + week(MON[2], 12)
    s = heavy_week_alert(items, MON[2] - timedelta(days=2))
    assert s and "Your usual week is about 6" in s.message


def test_heavy_semester_never_becomes_normal():
    items = sum((week(m, 24) for m in MON[:5]), [])
    alerts = replay_forecast(items, MON[0] - timedelta(days=7), MON[4])
    assert len(alerts) == 5                                           # every heavy week warned


def test_start_first_list_puts_tests_before_videos():
    items = week(MON[1], 20) + [{"due": MON[1] + timedelta(days=3), "course": "SQL", "title": "Final Exam"}]
    s = heavy_week_alert(items, MON[1] - timedelta(days=2))
    first = s.message.split("Start this weekend: ")[1]
    assert first.startswith("Final Exam (SQL, Thu)")
    assert "lecture videos are quick wins" in s.message
