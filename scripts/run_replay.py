"""Replay a student record through the Adaptive Learning Engine.

Needs data/fall2026_history.csv and data/live_todo_2026-12-10.csv, which are
kept private (not in this public repo). Run from the repo root:  python scripts/run_replay.py
"""
import csv, json, os, sys
from datetime import date
from collections import Counter, defaultdict
sys.path.insert(0, ".")
from annalyseos.adaptive_engine import Event, AdaptiveLearningEngine, live_triage

def load(path):
    out = []
    for r in csv.DictReader(open(path)):
        out.append(Event(date.fromisoformat(r["due"]), r["course"], r["item"], r["type"],
                         float(r["points"]), float(r["earned"]) if r["earned"] else None,
                         r["outcome"], [g for g in r["gates"].split(";") if g]))
    return out

events = load("data/fall2026_history.csv")
eng = AdaptiveLearningEngine(risk_threshold=0.6, lookahead_days=3)
eng.replay(events, date(2026, 9, 1), date(2026, 11, 12))

# When the student actually found each problem (their own reviews): Oct 11 list, Nov 10 audit
REVIEWS = [date(2026, 10, 11), date(2026, 11, 10)]
def discovered(d):
    return next((r for r in REVIEWS if r > d), None)

# first engine alert per course vs actual discovery
first_alert = {}
for s in sorted(eng.suggestions, key=lambda s: s.day):
    if s.course != "All courses" and s.rule != "R6 Early warning":
        first_alert.setdefault(s.course, s.day)
first_miss = {}
for e in sorted(events, key=lambda e: e.due):
    if e.missed:
        first_miss.setdefault(e.course, e.due)
detect = []
for c, fm in first_miss.items():
    actual = discovered(fm)
    eng_day = first_alert.get(c)
    pts_after = sum(e.points for e in events if e.course == c and e.missed and eng_day and e.due > eng_day)
    items_after = sum(1 for e in events if e.course == c and e.missed and eng_day and e.due > eng_day)
    detect.append({"course": c, "first_miss": fm.isoformat(),
                   "engine_alert": eng_day.isoformat() if eng_day else None,
                   "you_found_it": actual.isoformat() if actual else None,
                   "days_earlier": (actual - eng_day).days if eng_day and actual else None,
                   "misses_after_alert": items_after, "points_after_alert": pts_after})

# model accuracy: predictions made BEFORE each due date
preds = eng.predictions
brier = sum((p - m) ** 2 for _, p, m, _ in preds) / len(preds)
flagged = [(e, p) for e, p, m, _ in preds if p >= eng.risk_threshold]
hit = sum(1 for e, p in flagged if e.missed)
missed_total = sum(1 for e in events if e.missed)
caught = sum(1 for e, p, m, _ in preds if p >= eng.risk_threshold and m)

weekly = defaultdict(lambda: {"missed": 0, "done": 0})
for e in events:
    wk = e.due.isocalendar()[1]
    weekly[wk]["missed" if e.missed else "done"] += 1

summary = {
    "events": len(events),
    "missed_or_late": missed_total,
    "points_lost": sum(e.points - (e.earned or 0) for e in events if e.missed),
    "suggestions": len(eng.suggestions),
    "by_rule": Counter(s.rule for s in eng.suggestions),
    "by_approval": Counter(s.approval for s in eng.suggestions),
    "brier": round(brier, 3),
    "baseline_brier_50pct": 0.25,
    "flagged_ahead": len(flagged), "flag_precision": round(hit / len(flagged), 2) if flagged else None,
    "misses_flagged_ahead": caught,
    "detection": detect,
    "weekly": {k: v for k, v in sorted(weekly.items())},
}
timeline = [{"day": s.day.isoformat(), "rule": s.rule, "course": s.course, "approval": s.approval,
             "points": s.points_at_stake, "message": s.message} for s in sorted(eng.suggestions, key=lambda s: s.day)]
predictions = [{"item": e.item, "course": e.course, "due": e.due.isoformat(),
                "predicted_on": d.isoformat(), "risk": round(p, 2), "actual": e.outcome}
               for e, p, m, d in preds]

live = live_triage(list(csv.DictReader(open("data/live_todo_2026-12-10.csv"))), date(2026, 12, 10))

os.makedirs("results", exist_ok=True)
json.dump({"summary": summary, "timeline": timeline, "predictions": predictions, "live": live},
          open("results/replay_results.json", "w"), indent=2, default=str)
print(json.dumps(summary, indent=1, default=str))
print("\nFIRST 15 ALERTS")
for t in timeline[:15]:
    print(t["day"], t["rule"], "|", t["course"], "|", t["message"][:90])
print("\nLIVE TODAY")
for l in live:
    print(l["level"], "|", l["task"], "|", l["action"])
