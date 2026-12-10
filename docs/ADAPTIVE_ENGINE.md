# AnnalyseOS Module: Adaptive Learning Engine (ALE) v0.1

Author: Annalyse Crane · MGCCC AI & Data Technology · December 2026

## Purpose

The engine learns each student's patterns as work comes in and suggests support early, before small slips become failing grades. It learns and suggests on its own. Any action with real consequences (contacting an instructor, flagging a student) waits for a person's approval. It never produces a score that judges a student.

It has two sides:

- **Student side:** catches drift early, explains why, and builds a catch-up plan.
- **Teacher side:** keeps instructors informed and students connected without adding to an instructor's workload.

## Student-side rules

| Rule | Fires when | Suggestion | Approval |
|---|---|---|---|
| R1 Missed streak | 2+ misses in one course within 14 days | Schedule a catch-up block, check what's blocking | Student |
| R2 Prerequisite lock | A missed item gates later modules | Finish it now; ask about unlocking if closed | Human |
| R3 Overload check-in | 3+ misses across 2+ courses in a week | Treat as a life or workload event: check-in and triage | Student |
| R4 Type pattern | Same kind of work keeps slipping | Batch it weekly; check tool access (MyLab, PC-only) | Student |
| R5 Recovery queue | Any zero recorded | Add to make-up list with proof; draft late-work request | Human |
| R6 Early warning | Model risk of 60% or more, 3 days before due | "Start it today" nudge | Auto |

R6 is an online Beta-Bernoulli learner by course and by assignment type. It predicts before each due date and updates after the result, so it adapts to each student without any training data up front.

## Teacher-side rules

| Rule | What it does |
|---|---|
| T1 Outbox guard | Holds student-to-instructor messages and merges them into one weekly digest per instructor. Real blockers still go out right away. |
| T2 Status page | Progress updates go to a live page, never to email |
| T3 Grading packet | One make-up packet per course, ranked by points, with proof attached once. Items under the instructor's cutoff are listed, not requested. |
| T4 Pre-submit check | Checks the file format against the assignment before sending |
| T5 Instructor view | One roster page with suggested actions sorted by impact; one-click approve or decline |
| T6 Quiet hours | No student-triggered messages during finals week except urgent ones |
| T7 Class pulse | Class-level attention trend per week, never a per-student score |
| T8 Weekly class note | Drafted 5-line update in the instructor's voice; one-click approve |
| T9 Ask-once FAQ | Groups repeat questions so the instructor answers once |
| T10 Receipts | Automatic "received, reviewing by [date]" so students aren't left guessing |
| T11 Want-more packs | Optional stretch labs, mini-projects and cert paths |
| T12 Recognition | Opt-in shout-outs for improvement, not just top scores |

## Test run on real data (Fall 2026)

**Replay setup:** 29 dated items from Sept 7 to Nov 9, replayed day by day. The engine only saw each result after its due date.

**Results:**

- 26 of 29 items slipped before the system was in use, losing 1,733 points.
- The engine flagged every course the day after its first miss, 3 to 33 days before the problem was actually found (Oct 11 and Nov 10 reviews).
- 1,410 points came due after the first warning in each course.
- R6 early warnings: 23 made, 20 correct (87% precision). Brier score was 0.166, compared with 0.25 for a coin flip.
- After the Nov 10 turnaround (audit, tracker, scheduled calendar): on-time submissions, the SAS A00-215 exam passed (72%), CodePath WEB101 Honors, Google Cybersecurity and Google AI certificates, and all finals completed.

**What-if estimate (clearly an estimate):** catching up on half to all of the flagged work at the student's usual score (84.9%) recovers 598 to 1,196 points, which is 35% to 69% of points lost. Converting that to course grades needs Canvas totals and category weights.

**Teacher-side test:** 24 real emails to one instructor (Nov 25 to Dec 2) were replayed through T1 to T3. That would have been 5 messages instead: 1 urgent, 2 course packets and 2 digests, a 79% reduction.

## Live mode

`live_triage()` runs on today's open task list. It sorts items into Today, Overdue plan and Next 48h, and holds any follow-up message for the student's OK.

## Files

- `annalyseos/adaptive_engine.py`: student-side rules, online risk model, replay and live triage
- `annalyseos/instructor_side.py`: teacher-side load guard and grading packet
- `scripts/run_replay.py`: reproduces the test run (the real student records it reads are kept private and are not in this repo)
- `tests/test_adaptive_engine.py`: tests on made-up data

## Privacy

Student records stay with the student. Instructors see class-level trends plus what a student chooses to share. Life circumstances are never inferred: the overload rule reads patterns in the work, not personal details.
