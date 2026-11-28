"""Continuum catch-up planner: the workflow Annalyse actually used to recover her semester.

Paste one item per line as  Course | Item | Status note  and it sorts everything into:
  - Do now:            still open / missing / zero but submittable
  - Ask instructor:    closed but might be reopened, needs manual grading, or unclear
  - Closed, learn anyway: locked for good; do it for the skill, note it in the status email
  - Done:              submitted / graded / complete (counts as a win)
Then it spreads the 'Do now' items over the days left.
"""
from datetime import date, timedelta

RULES = [
    ("Done", ("submitted", "graded", "complete", "done", "finished", "regraded")),
    ("Closed, learn anyway", ("closed for good", "locked", "no late", "not accepted", "past final")),
    ("Ask instructor", ("closed", "reopen", "manual", "extension", "unclear", "email", "excused", "?")),
    ("Do now", ("missing", "zero", "0/", "open", "due", "late", "not started", "todo", "to do")),
]


def classify(note: str) -> str:
    n = note.lower()
    for bucket, words in RULES:
        if any(w in n for w in words):
            return bucket
    return "Do now"


def parse(text: str):
    items = []
    for line in text.strip().splitlines():
        parts = [p.strip() for p in line.split("|")]
        if not parts or not parts[0]:
            continue
        course, item, note = (parts + ["", ""])[:3] if len(parts) >= 2 else ("General", parts[0], "")
        items.append({"course": course, "item": item, "note": note, "bucket": classify(note)})
    return items


def plan(items, days=5, start=None):
    start = start or date.today()
    todo = [i for i in items if i["bucket"] == "Do now"]
    schedule = {}
    for k, it in enumerate(todo):
        d = start + timedelta(days=k % max(days, 1))
        schedule.setdefault(d.strftime("%a %b %d"), []).append(f"{it['course']}: {it['item']}")
    return schedule


def format_plan(text: str, days=5) -> str:
    items = parse(text)
    if not items:
        return "Paste one item per line: `Course | Item | Status note`"
    out = []
    order = ["Done", "Do now", "Ask instructor", "Closed, learn anyway"]
    icons = {"Done": "🏆", "Do now": "▶️", "Ask instructor": "✉️", "Closed, learn anyway": "📘"}
    for b in order:
        group = [i for i in items if i["bucket"] == b]
        if group:
            out.append(f"### {icons[b]} {b} ({len(group)})")
            out += [f"- **{i['course']}**: {i['item']}" + (f" _({i['note']})_" if i["note"] else "") for i in group]
    sched = plan(items, days)
    if sched:
        out.append(f"### 📅 Plan for the next {days} days")
        for d, tasks in sched.items():
            out.append(f"- **{d}:** " + "; ".join(tasks))
    done = sum(i["bucket"] == "Done" for i in items)
    out.append(f"\nYou've already finished **{done} of {len(items)}** items. That's progress worth recognizing.")
    return "\n".join(out)
