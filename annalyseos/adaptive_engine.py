"""
AnnalyseOS — Adaptive Learning Engine (ALE) v0.1
Author: Annalyse Crane

Learns a student's patterns as events arrive (online learning) and suggests
support actions. Core rule: the engine LEARNS and SUGGESTS on its own, but any
action with real consequences (contacting an instructor, flagging a student)
waits for human approval. It never produces a punitive score.

Three parts:
  1. PatternDetector  - transparent rules (streaks, overload, prerequisite chains,
                        repeated assignment types, lock-window risk)
  2. OnlineRiskModel  - Beta-Bernoulli learner per course and per assignment type;
                        predicts miss risk BEFORE a due date, updates AFTER
  3. ActionPlanner    - turns signals into suggestions with an approval level
Every decision is written to a log with the reason, so it can be explained.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from datetime import date, timedelta
from collections import defaultdict

APPROVAL = {"auto": "Engine can do this itself",
            "student": "Student confirms",
            "human": "Needs human approval"}


@dataclass
class Event:
    due: date
    course: str
    item: str
    type: str
    points: float
    earned: float | None
    outcome: str          # on_time | late | missed | blocked
    gates: list[str] = field(default_factory=list)

    @property
    def missed(self) -> bool:
        return self.outcome in ("missed", "blocked", "late")


@dataclass
class Suggestion:
    day: date
    rule: str
    course: str
    message: str
    approval: str
    points_at_stake: float = 0.0
    reason: str = ""


class OnlineRiskModel:
    """Beta-Bernoulli learner. Starts neutral and adapts with every outcome."""

    def __init__(self, prior_a=1.0, prior_b=1.0, w_course=0.6):
        self.a = defaultdict(lambda: prior_a)
        self.b = defaultdict(lambda: prior_b)
        self.w_course = w_course
        self.seen = defaultdict(int)

    def _rate(self, key):
        return self.a[key] / (self.a[key] + self.b[key])

    def predict(self, ev: Event) -> float:
        c, t = ("course", ev.course), ("type", ev.type)
        # trust each signal more as it collects evidence
        nc, nt = self.seen[c], self.seen[t]
        wc = self.w_course * (1 + nc) / (2 + nc + nt) * 2
        wc = min(max(wc, 0.2), 0.8)
        return wc * self._rate(c) + (1 - wc) * self._rate(t)

    def update(self, ev: Event):
        for key in (("course", ev.course), ("type", ev.type)):
            if ev.missed:
                self.a[key] += 1
            else:
                self.b[key] += 1
            self.seen[key] += 1


class PersonalBaseline:
    """Adaptive thresholds: learns each person's own normal on-time rate, so the
    streak rule (R1) fires on a change from *their* normal instead of one fixed
    number for everyone. Until it has enough history it uses the default rule.
    Struggling is never treated as "normal": if a person's usual miss rate is above
    the ceiling, every streak still alerts. Baselines only quiet alarms for people
    who are doing fine and have a small, typical slip."""

    def __init__(self, min_history=6, margin=0.25, ceiling=0.3):
        self.outcomes: list[bool] = []          # True = missed
        self.min_history = min_history
        self.margin = margin
        self.ceiling = ceiling

    def add(self, missed: bool):
        self.outcomes.append(missed)

    def ready(self) -> bool:
        return len(self.outcomes) >= self.min_history

    def normal_miss_rate(self) -> float:
        # smoothed so one early miss doesn't define a person
        return (sum(self.outcomes) + 1) / (len(self.outcomes) + 2)

    def is_drift(self, recent: list[bool]) -> bool:
        if not self.ready() or not recent:
            return True                          # cold start: fall back to default rule
        if self.normal_miss_rate() >= self.ceiling:
            return True                          # struggling is never "normal"
        return sum(recent) / len(recent) >= self.normal_miss_rate() + self.margin


class PatternDetector:
    def __init__(self, baseline: PersonalBaseline | None = None):
        self.history: list[Event] = []
        self.fired: set[tuple] = set()
        self.baseline = baseline

    def _once(self, key) -> bool:
        if key in self.fired:
            return False
        self.fired.add(key)
        return True

    def observe(self, ev: Event, today: date, upcoming: list[Event]) -> list[Suggestion]:
        self.history.append(ev)
        out = []
        h = self.history

        # R1 missed streak in a course (2+ misses within 14 days)
        recent = [e for e in h if e.course == ev.course and e.missed
                  and (ev.due - e.due).days <= 14]
        # compare this person's last 3 items in the course with their own normal
        window = [e.missed for e in h if e.course == ev.course and (ev.due - e.due).days <= 14][-3:]
        drift = self.baseline.is_drift(window) if self.baseline else True
        if ev.missed and len(recent) >= 2 and drift and \
                self._once(("R1", ev.course, ev.due.isocalendar()[1])):
            at_stake = sum(u.points for u in upcoming if u.course == ev.course)
            out.append(Suggestion(today, "R1 Missed streak", ev.course,
                f"{len(recent)} missed or late items in {ev.course} within 14 days. "
                "Schedule a catch-up block and check what's blocking progress.",
                "student", at_stake,
                f"Streak: {', '.join(e.item for e in recent[-3:])}"))

        # R2 prerequisite chain: a miss that locks later items
        if ev.missed and ev.gates and self._once(("R2", ev.item)):
            locked = [u for u in upcoming if u.item in ev.gates]
            pts = sum(u.points for u in locked) + ev.points
            out.append(Suggestion(today, "R2 Prerequisite lock", ev.course,
                f"'{ev.item}' gates {len(ev.gates)} later items. Finishing it now "
                f"keeps {pts:.0f} points reachable. Ask instructor about unlocking if closed.",
                "human", pts, "Canvas module prerequisite"))

        # R3 cross-course overload (3+ misses in 2+ courses within 7 days)
        week = [e for e in h if e.missed and (ev.due - e.due).days <= 7]
        courses = {e.course for e in week}
        if ev.missed and len(week) >= 3 and len(courses) >= 2 and \
                self._once(("R3", ev.due.isocalendar()[1])):
            out.append(Suggestion(today, "R3 Overload check-in", "All courses",
                f"{len(week)} misses across {len(courses)} courses this week. "
                "This looks like a life or workload event, not effort. "
                "Offer a check-in and a triage plan (what's due next first).",
                "student", 0, ", ".join(sorted(courses))))

        # R4 repeated assignment type (same type missed 2+ times)
        same = [e for e in h if e.type == ev.type and e.course == ev.course and e.missed]
        if ev.missed and len(same) >= 2 and self._once(("R4", ev.course, ev.type)):
            out.append(Suggestion(today, "R4 Type pattern", ev.course,
                f"'{ev.type}' items keep slipping in {ev.course} ({len(same)} so far). "
                "Batch them into one weekly session; check tool access (PC-only? MyLab?).",
                "student", sum(u.points for u in upcoming
                               if u.type == ev.type and u.course == ev.course)))

        # R5 recovery: closed zero in a course with a known late-work window
        if ev.outcome == "missed" and ev.points > 0 and self._once(("R5", ev.item)):
            out.append(Suggestion(today, "R5 Recovery queue", ev.course,
                f"Add '{ev.item}' ({ev.points:.0f} pts) to the make-up queue with "
                "proof-of-work. Draft a polite late-work request.",
                "human", ev.points, "Zero recorded"))
        return out


class AdaptiveLearningEngine:
    def __init__(self, risk_threshold=0.6, lookahead_days=3, model: OnlineRiskModel | None = None,
                 baseline: PersonalBaseline | None = None):
        self.model = model or OnlineRiskModel()
        self.detector = PatternDetector(baseline)
        self.risk_threshold = risk_threshold
        self.lookahead = lookahead_days
        self.predictions = []   # (item, predicted risk, actual missed, predicted_on)
        self.suggestions: list[Suggestion] = []
        self.log = []

    def replay(self, events: list[Event], start: date, end: date):
        """Day-by-day replay. The engine only ever sees outcomes after due dates."""
        events = sorted(events, key=lambda e: e.due)
        predicted = set()
        day = start
        while day <= end:
            # 1) predict items coming due within lookahead (before outcome is known)
            for ev in events:
                if ev.item in predicted:
                    continue
                if 0 <= (ev.due - day).days <= self.lookahead:
                    p = self.model.predict(ev)
                    predicted.add(ev.item)
                    self.predictions.append((ev, p, ev.missed, day))
                    if p >= self.risk_threshold:
                        s = Suggestion(day, "R6 Early warning", ev.course,
                            f"'{ev.item}' due {ev.due:%b %d} has {p:.0%} miss risk "
                            "from your recent pattern. Start it today.",
                            "auto", ev.points, "Online model")
                        self.suggestions.append(s)
            # 2) outcomes become known the day after each due date
            for ev in events:
                if ev.due + timedelta(days=1) == day:
                    upcoming = [u for u in events if u.due > ev.due]
                    new = self.detector.observe(ev, day, upcoming)
                    if self.detector.baseline is not None:
                        self.detector.baseline.add(ev.missed)
                    self.suggestions.extend(new)
                    self.model.update(ev)
                    self.log.append((day, ev.item, ev.outcome))
            day += timedelta(days=1)
        return self


def live_triage(todo_rows, today: date):
    """Real-time mode: run the planner on today's open task list."""
    out = []
    for r in todo_rows:
        if r["status"] in ("Done", "Skip"):
            continue
        do_by = date.fromisoformat(r["do_by"])
        hard = date.fromisoformat(r["hard_deadline"]) if r.get("hard_deadline") else None
        days_hard = (hard - today).days if hard else None
        if hard and days_hard is not None and days_hard <= 1:
            level, why = "Today", f"hard deadline {hard:%b %d}"
        elif do_by < today:
            level, why = "Overdue plan", f"planned for {do_by:%b %d}"
        elif (do_by - today).days <= 2:
            level, why = "Next 48h", f"planned for {do_by:%b %d}"
        else:
            continue
        if r["status"] == "Waiting":
            action = "Follow up (needs your OK to send)"
        elif hard and days_hard is not None and days_hard > 14:
            action = "On track: hard deadline far enough to reschedule"
        else:
            action = "Do it or reschedule"
        out.append({"level": level, "task": r["task"], "category": r["category"],
                    "status": r["status"], "why": why, "action": action})
    order = {"Today": 0, "Overdue plan": 1, "Next 48h": 2}
    return sorted(out, key=lambda x: order[x["level"]])
