"""
AnnalyseOS — Live Feeds (real data in, no CSVs)
Author: Annalyse Crane

Turns the student's own systems into engine events, read-only:

  parse_ics()        - any calendar feed in iCal format: Canvas "Calendar Feed" link
                       or Google Calendar "Secret address in iCal format"
  canvas_events()    - Canvas REST submissions (missing / late / submitted / score)
  fetch_canvas()     - optional live call using the student's own Canvas access token
                       (set CANVAS_URL and CANVAS_TOKEN; never stored in code)

The engine never writes to Canvas or the calendar. It only reads.
"""
from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import date, datetime

from .adaptive_engine import Event

_TYPE_WORDS = [("exam", "test"), ("test", "test"), ("final", "test"), ("quiz", "quiz"),
               ("lab", "lab"), ("simulation", "simulation"), ("discussion", "discussion"),
               ("lecture", "video"), ("video", "video"), ("notebook", "notebook"),
               ("project", "project")]


def guess_type(title: str) -> str:
    t = title.lower()
    return next((kind for word, kind in _TYPE_WORDS if word in t), "homework")


def _unfold(text: str) -> list[str]:
    # iCal folds long lines: a line starting with a space continues the previous one
    return re.sub(r"\r?\n[ \t]", "", text).splitlines()


def _ics_date(value: str) -> date:
    return datetime.strptime(value[:8], "%Y%m%d").date()


def parse_ics(text: str) -> list[dict]:
    """Return upcoming items: [{'due', 'title', 'course', 'type'}]."""
    items, cur = [], None
    for line in _unfold(text):
        if line == "BEGIN:VEVENT":
            cur = {}
        elif line == "END:VEVENT" and cur is not None:
            if "due" in cur and "title" in cur:
                m = re.search(r"\[(.+?)\]\s*$", cur["title"])   # Canvas adds [Course Name]
                course = m.group(1) if m else cur.get("course", "General")
                title = re.sub(r"\s*\[.+?\]\s*$", "", cur["title"])
                items.append({"due": cur["due"], "title": title, "course": course,
                              "type": guess_type(title)})
            cur = None
        elif cur is not None and ":" in line:
            key, value = line.split(":", 1)
            key = key.split(";")[0]
            if key in ("DTSTART", "DUE"):
                cur["due"] = _ics_date(value)
            elif key == "SUMMARY":
                cur["title"] = value.replace("\\,", ",").strip()
    return sorted(items, key=lambda i: i["due"])


def canvas_events(submissions: list[dict], course: str, today: date) -> list[Event]:
    """Canvas /courses/:id/students/submissions?include[]=assignment -> engine Events.
    Only past-due items become outcomes; future ones are left for prediction."""
    out = []
    for s in submissions:
        a = s.get("assignment") or {}
        due_at = a.get("due_at")
        if not due_at:
            continue
        due = datetime.fromisoformat(due_at.replace("Z", "+00:00")).date()
        if due >= today:
            continue
        points = float(a.get("points_possible") or 0)
        score = s.get("score")
        if s.get("missing") or (s.get("workflow_state") == "unsubmitted"):
            outcome = "missed"
        elif s.get("late"):
            outcome = "late"
        else:
            outcome = "on_time"
        out.append(Event(due, course, a.get("name", "Untitled"), guess_type(a.get("name", "")),
                         points, float(score) if score is not None else None, outcome, []))
    return sorted(out, key=lambda e: e.due)


def fetch_canvas(course_id: str, base_url: str | None = None, token: str | None = None) -> list[dict]:
    """Read-only Canvas call with the student's own token (Account > Settings > New Access Token)."""
    base_url = base_url or os.environ["CANVAS_URL"]          # e.g. https://mgccc.instructure.com
    token = token or os.environ["CANVAS_TOKEN"]
    url = (f"{base_url}/api/v1/courses/{course_id}/students/submissions"
           "?student_ids[]=self&include[]=assignment&per_page=100")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {token}"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())
