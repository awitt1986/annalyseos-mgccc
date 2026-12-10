"""
AnnalyseOS — Heavy Week Ahead (R7 load forecast)
Author: Annalyse Crane

The other rules react after something slips. This one looks ahead: every Saturday
it reads the calendar for the coming week, and if the week is heavy, it warns
before the week starts and builds a "start this weekend" list.

A week is heavy if it has `heavy_items` or more items (a fixed line, so a heavy
semester never becomes "normal"), or if it jumps above `factor` times the person's
usual week (median of past full weeks) and has at least `min_items` items.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from datetime import date, timedelta
from statistics import median

from .adaptive_engine import Suggestion
from .live_feeds import guess_type

# what to start first: big, hard-to-make-up work before quick wins
PRIORITY = {"test": 0, "project": 1, "homework": 2, "notebook": 3, "lab": 3,
            "simulation": 3, "quiz": 4, "discussion": 5, "video": 6}


def week_start(d: date) -> date:
    return d - timedelta(days=d.weekday())        # Monday


def weekly_load(items: list[dict]) -> dict[date, list[dict]]:
    weeks: dict[date, list[dict]] = defaultdict(list)
    for i in items:
        weeks[week_start(i["due"])].append(i)
    return dict(sorted(weeks.items()))


def heavy_week_alert(items: list[dict], today: date, heavy_items=20, min_items=10,
                     factor=1.5, full_week=5):
    """Called on a weekend day: returns a Suggestion for next week if it is heavy."""
    monday = week_start(today) + timedelta(days=7)
    weeks = weekly_load(items)
    upcoming = weeks.get(monday, [])
    past = [len(v) for w, v in weeks.items() if w <= week_start(today) and len(v) >= full_week]
    usual = median(past) if past else None
    jump = usual is not None and len(upcoming) > factor * usual and len(upcoming) >= min_items
    if len(upcoming) < heavy_items and not jump:
        return None
    threshold = heavy_items if len(upcoming) >= heavy_items else factor * usual
    by_course = Counter(i["course"] for i in upcoming)
    typed = [dict(i, type=i.get("type") or guess_type(i["title"])) for i in upcoming]
    start_first = sorted(typed, key=lambda i: (PRIORITY.get(i["type"], 2), i["due"]))[:5]
    quick = sum(1 for i in typed if i["type"] == "video")
    courses = ", ".join(f"{c} {n}" for c, n in by_course.most_common())
    first = "; ".join(f"{i['title']} ({i['course']}, {i['due']:%a})" for i in start_first)
    usual_txt = f" Your usual week is about {usual:.0f}." if usual else ""
    msg = (f"Heavy week ahead: {len(upcoming)} items starting {monday:%b %d} ({courses}).{usual_txt} "
           f"Start this weekend: {first}."
           + (f" {quick} lecture videos are quick wins to fit into short breaks." if quick else ""))
    return Suggestion(today, "R7 Heavy week ahead", "All courses", msg, "auto",
                      0.0, f"{len(upcoming)} items vs threshold {threshold:.0f}")


def replay_forecast(items: list[dict], start: date, end: date, **kw) -> list[Suggestion]:
    """Run the forecast every Saturday between start and end."""
    out, day = [], start
    while day <= end:
        if day.weekday() == 5:                       # Saturday
            s = heavy_week_alert(items, day, **kw)
            if s:
                out.append(s)
        day += timedelta(days=1)
    return out
