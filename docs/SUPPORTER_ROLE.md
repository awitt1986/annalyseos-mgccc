# AnnalyseOS Module: Supporter Role v0.1

Author: Annalyse Crane · December 2026

## One engine, two kinds of supporter

AnnalyseOS is a continuity system for lives that get interrupted. The same engine serves two groups by swapping one setting:

```python
from annalyseos.supporter import get_profile
profile = get_profile("teacher")     # students who fall behind after life interruptions
profile = get_profile("caregiver")   # people living with memory loss, such as Alzheimer's
```

This is support, not treatment. It helps people compensate, stay independent longer and lighten the supporter's load. It never diagnoses and never scores the person.

| Feature | Teacher setting | Caregiver setting |
|---|---|---|
| "Where was I?" card | Welcome back, last thing finished, do next | Today's date, where you are, what's next, who to call |
| Urgent (interrupts now) | Exam locks soon, blocked access | Missed medication, left safe area, no check-in |
| Digest | Weekly | Daily |
| Recall practice | Course facts | Names, faces, key facts |
| Tone | Encourage | Reassure |
| Privacy | School records rules (FERPA): coursework only | Health information: approved caregivers only, kept on device where possible |

Journal entries, mood notes and details of missed recall answers always stay private, whatever the setting.

## Routing

Every signal goes to one of three places:

- **now:** an urgent alert to a supporter
- **digest:** held for one calm summary, wins listed first
- **private:** stays with the person

## Recall practice (spaced retrieval)

- Each success doubles the wait before the next review (1, 2, 4, 8 days, up to 30).
- A success that needed a hint keeps the same wait.
- A miss shows the hint and the answer kindly ("That's okay…") and returns to 1 day.
- The digest shows a gentle trend ("3 of 5 items are steady"), never a score.

## Automation and response time

| Piece | What it does |
|---|---|
| Response tracker | Learns each supporter's typical response time and the hour they usually read messages |
| Fastest responder | Sends urgent alerts to whoever usually answers fastest |
| Digest timing | Delivers each digest at the hour that supporter usually reads |
| Escalation | No acknowledgement in time sends the alert to a backup, once (missed medication 30 min, left safe area 5 min, teacher alerts 24 h) |
| Auto-resolve | A later signal ("medication taken", "checked in") cancels the alert, so there are no false alarms |
| Dedupe | The same alert within 60 minutes is merged into one |
| Receipts | The person is told their supporter has been notified |

## Files

- `annalyseos/supporter.py`: profiles, routing, digest, "Where was I?" card, recall practice, response tracker, alert queue
- `tests/test_supporter.py`: 19 tests on made-up data

## Before real-world use

- Review with memory-care professionals and with instructors.
- Get consent from the person, or their legal representative, for every supporter.
- Keep health data on the device by default.
- Test with real users before relying on any alert for safety. This is not a medical alert system.
