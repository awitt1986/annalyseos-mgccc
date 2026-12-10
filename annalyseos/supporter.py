"""
AnnalyseOS — Supporter Role v0.1
Author: Annalyse Crane

One continuity engine, two kinds of supporter. The engine watches patterns,
holds non-urgent news for one calm digest, and only interrupts for real concerns.
Swap the supporter and the rules, privacy, alerts and wording change with it:

    supporter_type = "teacher"    -> students who fall behind after life interruptions
    supporter_type = "caregiver"  -> people living with memory loss (e.g. Alzheimer's)

This is support, not treatment: it helps people compensate, stay independent and
reduce supporter load. It never diagnoses, and it never scores the person.

Parts
  SupporterProfile  - who the supporter is, what they may see, what is urgent, tone
  route_signal()    - "now" (interrupt), "digest" (wait), or "private" (person only)
  build_digest()    - one calm summary instead of many messages
  where_was_i()     - the "Where was I?" card shown when the person comes back
  RecallPractice    - spaced retrieval with hints first (no "wrong" buzzer)
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass(frozen=True)
class SupporterProfile:
    kind: str
    supporter_label: str          # what the person calls their supporter
    person_label: str             # what the supporter calls the person
    urgent: frozenset             # signal kinds that interrupt right away
    shared: frozenset             # signal kinds the supporter may see at all
    digest_every_days: int
    privacy_rule: str
    tone: str                     # "encourage" or "reassure"


PROFILES = {
    "teacher": SupporterProfile(
        kind="teacher",
        supporter_label="instructor",
        person_label="student",
        urgent=frozenset({"exam_locks_soon", "blocked_access"}),
        shared=frozenset({"exam_locks_soon", "blocked_access", "missed_item",
                          "makeup_ready", "overload", "win"}),
        digest_every_days=7,
        privacy_rule="School records rules (FERPA): coursework only. Life details stay with "
                     "the student unless they choose to share them.",
        tone="encourage",
    ),
    "caregiver": SupporterProfile(
        kind="caregiver",
        supporter_label="caregiver",
        person_label="your person",
        urgent=frozenset({"missed_medication", "left_safe_area", "no_check_in"}),
        shared=frozenset({"missed_medication", "left_safe_area", "no_check_in",
                          "routine_skipped", "recall_trend", "win"}),
        digest_every_days=1,
        privacy_rule="Health information: shared only with caregivers the person (or their "
                     "legal representative) approved, kept on the device where possible.",
        tone="reassure",
    ),
}

# Signals that never leave the person, whatever the supporter type.
ALWAYS_PRIVATE = frozenset({"journal", "mood_note", "recall_miss_detail"})


def get_profile(supporter_type: str) -> SupporterProfile:
    try:
        return PROFILES[supporter_type]
    except KeyError:
        raise ValueError(f"Unknown supporter_type {supporter_type!r}; "
                         f"choose one of {sorted(PROFILES)}") from None


def route_signal(signal: dict, profile: SupporterProfile) -> str:
    """Decide where a signal goes: 'now', 'digest' or 'private'."""
    kind = signal["kind"]
    if kind in ALWAYS_PRIVATE or kind not in profile.shared:
        return "private"
    if kind in profile.urgent:
        return "now"
    return "digest"


_DIGEST_LINES = {
    "teacher": {
        "missed_item": "{n} item(s) slipped this week: {details}.",
        "makeup_ready": "Make-up packet ready to review: {details}.",
        "overload": "Heavy week across courses ({details}). A short check-in may help.",
        "win": "Wins: {details}.",
    },
    "caregiver": {
        "routine_skipped": "Routine steps skipped: {details}.",
        "recall_trend": "Memory practice: {details}.",
        "win": "Good moments: {details}.",
    },
}


def build_digest(signals: list[dict], profile: SupporterProfile) -> str:
    """Combine every 'digest' signal into one short message for the supporter."""
    grouped: dict[str, list[str]] = {}
    for s in signals:
        if route_signal(s, profile) == "digest":
            grouped.setdefault(s["kind"], []).append(s.get("detail", ""))
    if not grouped:
        return f"Nothing needs your attention this period. ({profile.person_label.capitalize()} is on track.)"
    lines = []
    templates = _DIGEST_LINES.get(profile.kind, {})
    # wins first: recognition before concerns
    for kind in sorted(grouped, key=lambda k: (k != "win", k)):
        details = "; ".join(d for d in grouped[kind] if d) or "see app"
        tmpl = templates.get(kind, "{kind}: {details}.")
        lines.append(tmpl.format(n=len(grouped[kind]), details=details, kind=kind))
    return "\n".join(lines)


def where_was_i(state: dict, profile: SupporterProfile, today: date) -> list[str]:
    """The card the person sees when they come back after a gap."""
    if profile.tone == "reassure":
        lines = [f"Today is {today:%A, %B %-d, %Y}."]
        if state.get("place"):
            lines.append(f"You are at {state['place']}.")
        if state.get("last_activity"):
            lines.append(f"Earlier you were {state['last_activity']}.")
        if state.get("next"):
            lines.append(f"Next: {state['next']}.")
        if state.get("who_to_call"):
            lines.append(f"If you need help, call {state['who_to_call']}.")
        return lines
    gap = state.get("days_away")
    lines = [f"Welcome back{f' after {gap} days' if gap else ''}. Here's where you left off."]
    if state.get("last_activity"):
        lines.append(f"Last thing you finished: {state['last_activity']}.")
    if state.get("next"):
        lines.append(f"Do next: {state['next']}.")
    if state.get("closed"):
        lines.append(f"Closed but worth learning anyway: {state['closed']}.")
    return lines


@dataclass
class RecallItem:
    prompt: str                   # e.g. "Who is this?" with a photo
    answer: str
    hint: str
    interval_days: int = 1
    due: date = field(default_factory=date.today)
    streak: int = 0


class RecallPractice:
    """Spaced retrieval: each success doubles the wait (1, 2, 4, 8... days, capped);
    a miss shows the hint and answer kindly and goes back to 1 day.
    Used for students (course facts) and for memory support (names, faces, key facts)."""

    MAX_INTERVAL = 30

    def __init__(self, items: list[RecallItem] | None = None):
        self.items = items or []

    def due_today(self, today: date) -> list[RecallItem]:
        return [i for i in self.items if i.due <= today]

    def record(self, item: RecallItem, remembered: bool, today: date,
               used_hint: bool = False) -> str:
        if remembered:
            item.streak += 1
            step = 1 if used_hint else 2
            item.interval_days = min(item.interval_days * step, self.MAX_INTERVAL) if item.streak > 1 \
                else item.interval_days
            item.due = today + timedelta(days=item.interval_days)
            return "Nice, you remembered." if not used_hint else "Good, the hint helped."
        item.streak = 0
        item.interval_days = 1
        item.due = today + timedelta(days=1)
        return f"That's okay. {item.hint} It's {item.answer}. We'll look again tomorrow."

    def trend(self) -> str:
        """A gentle summary for the digest; never a score of the person."""
        if not self.items:
            return "no practice items yet"
        steady = sum(1 for i in self.items if i.streak >= 2)
        return f"{steady} of {len(self.items)} practice items are steady"


# ---------------------------------------------------------------------------
# Automation and response time
# ---------------------------------------------------------------------------
from datetime import datetime  # noqa: E402
from statistics import median  # noqa: E402

# How long an urgent alert may wait for an acknowledgement before it escalates.
ESCALATE_AFTER_MIN = {
    "teacher": {"exam_locks_soon": 24 * 60, "blocked_access": 24 * 60},
    "caregiver": {"missed_medication": 30, "left_safe_area": 5, "no_check_in": 60},
}
# A later signal that resolves an earlier one, so nobody gets a false alarm.
RESOLVED_BY = {"missed_medication": "medication_taken", "no_check_in": "checked_in",
               "left_safe_area": "back_in_safe_area", "blocked_access": "access_restored"}
DEDUPE_WINDOW_MIN = 60


class ResponseTracker:
    """Learns how fast each supporter actually answers, so the engine can pick
    the fastest available person for urgent alerts and time digests to land when
    that supporter usually reads them."""

    def __init__(self):
        self.minutes: dict[str, list[float]] = {}
        self.read_hours: dict[str, list[int]] = {}

    def record(self, supporter: str, sent: datetime, acknowledged: datetime):
        self.minutes.setdefault(supporter, []).append((acknowledged - sent).total_seconds() / 60)
        self.read_hours.setdefault(supporter, []).append(acknowledged.hour)

    def typical_minutes(self, supporter: str) -> float | None:
        m = self.minutes.get(supporter)
        return median(m) if m else None

    def fastest(self, supporters: list[str]) -> str:
        """Known responders ranked by median response; unknown ones go last."""
        return sorted(supporters, key=lambda s: (self.typical_minutes(s) is None,
                                                 self.typical_minutes(s) or 0))[0]

    def best_digest_hour(self, supporter: str, default: int = 8) -> int:
        hours = self.read_hours.get(supporter)
        return int(median(hours)) if hours else default


@dataclass
class Alert:
    signal: dict
    raised: datetime
    sent_to: str
    acknowledged: bool = False
    escalated_to: str | None = None
    resolved: bool = False


class AlertQueue:
    """Automates the urgent path: send to the fastest supporter, auto-send a receipt
    to the person, cancel alerts a later signal resolves, drop duplicates, and
    escalate to the next supporter if nobody acknowledges in time."""

    def __init__(self, profile: SupporterProfile, supporters: list[str], tracker: ResponseTracker):
        self.profile = profile
        self.supporters = supporters
        self.tracker = tracker
        self.open: list[Alert] = []
        self.log: list[str] = []

    def ingest(self, signal: dict, now: datetime) -> str:
        kind = signal["kind"]
        # auto-resolve: a later "taken"/"checked in" closes the earlier alert
        for a in self.open:
            if not a.resolved and RESOLVED_BY.get(a.signal["kind"]) == kind:
                a.resolved = True
                self.log.append(f"{now:%H:%M} resolved {a.signal['kind']} (no action needed)")
                return "resolved"
        route = route_signal(signal, self.profile)
        if route != "now":
            return route
        # dedupe: same urgent signal still open within the window
        for a in self.open:
            if a.signal["kind"] == kind and not a.resolved and \
                    (now - a.raised).total_seconds() / 60 < DEDUPE_WINDOW_MIN:
                self.log.append(f"{now:%H:%M} duplicate {kind} merged")
                return "duplicate"
        to = self.tracker.fastest(self.supporters)
        self.open.append(Alert(signal, now, to))
        self.log.append(f"{now:%H:%M} sent {kind} to {to}; receipt sent to {self.profile.person_label}")
        return "now"

    def acknowledge(self, kind: str, now: datetime):
        for a in self.open:
            if a.signal["kind"] == kind and not a.acknowledged:
                a.acknowledged = True
                self.tracker.record(a.escalated_to or a.sent_to, a.raised, now)

    def tick(self, now: datetime) -> list[str]:
        """Call every few minutes. Escalates unacknowledged alerts once."""
        out = []
        limits = ESCALATE_AFTER_MIN.get(self.profile.kind, {})
        for a in self.open:
            if a.acknowledged or a.resolved or a.escalated_to:
                continue
            waited = (now - a.raised).total_seconds() / 60
            if waited >= limits.get(a.signal["kind"], 24 * 60):
                backups = [s for s in self.supporters if s != a.sent_to]
                if backups:
                    a.escalated_to = self.tracker.fastest(backups)
                    msg = f"{now:%H:%M} escalated {a.signal['kind']} to {a.escalated_to}"
                    self.log.append(msg)
                    out.append(msg)
        return out
