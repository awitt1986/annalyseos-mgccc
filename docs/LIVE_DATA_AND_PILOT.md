# AnnalyseOS: Live Data, Saved Memory, Personal Thresholds and Pilot Plan

Author: Annalyse Crane · December 2026

This update closes the four gaps that kept AnnalyseOS a demo:

| Gap | Fix | File |
|---|---|---|
| Ran on CSV files | Reads Canvas and calendar feeds directly, read-only | `annalyseos/live_feeds.py` |
| Forgot everything on restart | Saves engine memory in the same SQLite database | `annalyseos/state_store.py` |
| One fixed threshold for everyone | Personal baselines, with a ceiling so struggling is never "normal" | `annalyseos/adaptive_engine.py` |
| No real users | Pilot plan below | this file |

## 1. Live data (read-only)

**Easiest: a calendar feed (no password or token).**

1. In Canvas, open **Calendar**, then **Calendar Feed**, and copy the link.
2. Or in Google Calendar, open **Settings**, then your calendar, then **Secret address in iCal format**.
3. Pass the downloaded text to `parse_ics()`. It returns each item's due date, title, course and type.

**Full results: Canvas submissions** (missing, late, scores).

1. In Canvas, open **Account**, then **Settings**, then **New Access Token**.
2. Set two environment variables, never in code: `CANVAS_URL` (for example `https://mgccc.instructure.com`) and `CANVAS_TOKEN`.
3. Call `fetch_canvas(course_id)`, then `canvas_events(...)`, which turns past-due items into engine events.

The engine only reads. It never submits, edits or messages anything in Canvas.

## 2. Saved memory

`StateStore("annalyseos.db")` keeps four things between sessions:

- the risk model's counts, per person
- supporter response times
- recall practice items and their schedules
- each person's on-time history

Each person's data is kept separate. Tests confirm that a fresh connection, like an app restart, predicts exactly as before.

## 3. Personal thresholds

`PersonalBaseline` learns each person's normal on-time rate. The streak rule (R1) then fires on a change from their own normal (last 3 items compared with their history), not on one number for everyone.

**Safety ceiling:** if someone's usual miss rate is 30% or higher, every streak still alerts. An early version without the ceiling was replayed on a real fall semester record and went silent on three struggling courses. With the ceiling, all 13 streak alerts were kept. Baselines now only quiet alarms for people who are doing fine and have one typical slip.

## 4. Pilot plan

**Goal:** show that the engine helps real people, and that it reduces supporter load rather than adding to it.

| | Students (teacher setting) | Memory support (caregiver setting) |
|---|---|---|
| Who | 5–10 volunteer students and 1–2 instructors | 2–3 families, with guidance from a memory-care professional |
| Length | 6 weeks | 4 weeks |
| Data | Their own Canvas feed, opt-in | Routine check-ins and recall practice, entered on the device |

**Consent first:** a plain-language form covering what is collected, who sees it, and how to quit and delete everything at any time. For memory support, consent comes from the person or their legal representative.

**What we measure** (before and after):

- on-time rate, and days from a first miss to catching up
- number of messages supporters receive per week, and their response time
- alerts that were useful compared with false alarms
- a 3-question "Did this help? Did it feel respectful? Would you keep using it?" check-in every two weeks

**Stop rules:** pause right away if anyone feels judged or watched, or if any safety alert is missed. This is not a medical alert system and is never the only safety net.

**Reporting:** results are shared only as totals. Nobody's records appear in the repo.

## 5. Heavy week ahead (R7)

The other rules react after something slips. R7 looks ahead. Every Saturday it reads the calendar feed for the coming week and warns before a heavy week starts. Its message includes:

- the week's item count by course
- a "start this weekend" list, with tests and projects first
- the number of lecture videos that can fill short breaks

A week counts as heavy if it has 20 or more items (a fixed line, so a heavy semester never becomes "normal"), or if it jumps to 1.5 times the person's usual week with at least 10 items.

**Tested on a real fall semester calendar** (200 items across 5 courses):

- R7 warned before 4 weeks: Sept 14 (26 items), Sept 21 (24), Sept 28 (23) and Oct 12 (25).
- 20 of 26 tracked misses (77%) fell in a heavy week or the week right after one, even though those were only 6 of the 13 weeks.
- A first version based only on the person's own average stopped warning once heavy weeks became the average. The fixed line keeps every one of those warnings.

Code: `annalyseos/load_forecast.py`. Tests: `tests/test_load_forecast.py`.
