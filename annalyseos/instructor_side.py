"""
AnnalyseOS — Instructor Load Guard (teacher / observer side) v0.1
Author: Annalyse Crane

Goal: the student engine must never shift the load onto instructors.
Built from real feedback (Nov 30, 2026): an instructor's inbox was full, manual
grading had to be rationed, and small items (5-point lectures) would not be reopened.

Rules
  T1 Outbox guard     - student-to-instructor messages are held and merged into ONE
                        weekly digest per instructor (urgent exceptions only)
  T2 Status page      - progress updates go to a live status page, never to email
  T3 Grading packet   - make-up work is bundled into one packet per course, ranked by
                        points, with proof attached once; items under the instructor's
                        cutoff (default 10 pts) are listed but not requested
  T4 Pre-submit check - file format/naming checked against the assignment before
                        sending (e.g. "must be PowerPoint")
  T5 Instructor view  - one roster page: which students need what, sorted by impact,
                        with one-click approve / decline. Engine drafts; instructor decides.
  T6 Quiet hours      - no student-triggered messages during finals week except
                        T1 urgent exceptions

Engagement side (keeping students connected, informed and wanting more)
  T7  Class pulse       - class-level attention trend (logins, on-time rate, quiz
                          attempts, late-night submissions) per week; never a
                          per-student score. Flags "the class drifted in week 6".
  T8  Weekly class note - engine drafts a 5-line update in the instructor's voice
                          (what we did, what's next, one win, one heads-up, one
                          optional challenge); instructor approves with one click
  T9  Ask-once FAQ      - duplicate student questions are grouped; instructor answers
                          once for the whole class instead of 15 times
  T10 Receipts          - automatic "received, reviewing by <date>" when work or a
                          request arrives, so students aren't left guessing when an
                          instructor is too busy to reply
  T11 Want-more packs   - optional stretch challenges per module for students who
                          finish early or are curious (labs, mini-projects, certs)
  T12 Recognition       - opt-in weekly shout-outs for improvement, not just top
                          scores ("came back from 3 zeros to on-time 4 weeks running")
"""
from collections import defaultdict
from datetime import datetime

URGENT_KINDS = {"question"}          # a blocker that stops work (e.g. can't book exam)
DIGEST_ONLY = {"status", "forward", "share", "reply", "advising", "project_review"}
PACKET_KINDS = {"makeup_submission"}


def simulate_outbox(rows, cutoff_points=10):
    """Replay real sent emails through T1-T3 and return what the instructor would receive."""
    actual = len(rows)
    by_day = defaultdict(int)
    for r in rows:
        by_day[r["sent_utc"][:10]] += 1
    urgent = [r for r in rows if r["kind"] in URGENT_KINDS]
    packets = {r["course"] for r in rows if r["kind"] in PACKET_KINDS}
    digest_weeks = {datetime.fromisoformat(r["sent_utc"]).isocalendar()[1]
                    for r in rows if r["kind"] in DIGEST_ONLY}
    status_to_page = sum(1 for r in rows if r["kind"] == "status")
    forwards_merged = sum(1 for r in rows if r["kind"] == "forward")
    with_guard = len(urgent) + len(packets) + len(digest_weeks)
    return {
        "emails_actual": actual,
        "emails_with_guard": with_guard,
        "reduction_pct": round(100 * (1 - with_guard / actual), 1),
        "peak_day_actual": max(by_day.values()),
        "peak_day": max(by_day, key=by_day.get),
        "urgent_sent_now": len(urgent),
        "course_packets": len(packets),
        "weekly_digests": len(digest_weeks),
        "status_updates_moved_to_page": status_to_page,
        "forwards_merged_as_attachments": forwards_merged,
    }


def grading_packet(items, cutoff_points=10):
    """T3: rank make-up items by points; skip what the instructor said they won't reopen."""
    ranked = sorted(items, key=lambda i: -i["points"])
    ask = [i for i in ranked if i["points"] >= cutoff_points]
    skip = [i for i in ranked if i["points"] < cutoff_points]
    return {"request": ask, "listed_not_requested": skip,
            "points_requested": sum(i["points"] for i in ask)}
