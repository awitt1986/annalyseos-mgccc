"""
AnnalyseOS — State Store (engine memory that survives restarts)
Author: Annalyse Crane

Saves what the engines learn into the same SQLite database as checkpoints and wins
(IST 1513 SQL skills), so nothing is forgotten when the app closes:

  risk_counts  - the Adaptive Engine's online risk model (per course and per type)
  responses    - how fast each supporter answers (Supporter Role response tracker)
  recall_items - spaced-retrieval practice items and their schedules
  baselines    - each person's own on-time history (adaptive thresholds)
"""
from __future__ import annotations

import sqlite3
from datetime import date, datetime

from .adaptive_engine import OnlineRiskModel
from .supporter import RecallItem, ResponseTracker

SCHEMA = """
CREATE TABLE IF NOT EXISTS risk_counts (
    person TEXT NOT NULL, key_type TEXT NOT NULL, key TEXT NOT NULL,
    a REAL NOT NULL, b REAL NOT NULL, seen INTEGER NOT NULL,
    PRIMARY KEY (person, key_type, key)
);
CREATE TABLE IF NOT EXISTS responses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    supporter TEXT NOT NULL, sent TEXT NOT NULL, acknowledged TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS recall_items (
    person TEXT NOT NULL, prompt TEXT NOT NULL, answer TEXT NOT NULL, hint TEXT NOT NULL,
    interval_days INTEGER NOT NULL, due TEXT NOT NULL, streak INTEGER NOT NULL,
    PRIMARY KEY (person, prompt)
);
CREATE TABLE IF NOT EXISTS baselines (
    person TEXT NOT NULL, outcome_date TEXT NOT NULL, missed INTEGER NOT NULL
);
"""


class StateStore:
    def __init__(self, path="annalyseos.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript(SCHEMA)

    # ---- online risk model ----
    def save_model(self, person: str, model: OnlineRiskModel):
        rows = [(person, kt, k, model.a[(kt, k)], model.b[(kt, k)], model.seen[(kt, k)])
                for (kt, k) in set(model.a) | set(model.b)]
        self.conn.executemany(
            "INSERT OR REPLACE INTO risk_counts VALUES (?, ?, ?, ?, ?, ?)", rows)
        self.conn.commit()

    def load_model(self, person: str) -> OnlineRiskModel:
        model = OnlineRiskModel()
        for kt, k, a, b, seen in self.conn.execute(
                "SELECT key_type, key, a, b, seen FROM risk_counts WHERE person = ?", (person,)):
            model.a[(kt, k)], model.b[(kt, k)], model.seen[(kt, k)] = a, b, seen
        return model

    # ---- supporter response times ----
    def save_response(self, supporter: str, sent: datetime, acknowledged: datetime):
        self.conn.execute("INSERT INTO responses (supporter, sent, acknowledged) VALUES (?, ?, ?)",
                          (supporter, sent.isoformat(), acknowledged.isoformat()))
        self.conn.commit()

    def load_tracker(self) -> ResponseTracker:
        t = ResponseTracker()
        for s, sent, ack in self.conn.execute("SELECT supporter, sent, acknowledged FROM responses"):
            t.record(s, datetime.fromisoformat(sent), datetime.fromisoformat(ack))
        return t

    # ---- recall practice ----
    def save_recall(self, person: str, items: list[RecallItem]):
        self.conn.executemany(
            "INSERT OR REPLACE INTO recall_items VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(person, i.prompt, i.answer, i.hint, i.interval_days, i.due.isoformat(), i.streak)
             for i in items])
        self.conn.commit()

    def load_recall(self, person: str) -> list[RecallItem]:
        return [RecallItem(p, a, h, iv, date.fromisoformat(d), s) for p, a, h, iv, d, s in
                self.conn.execute("SELECT prompt, answer, hint, interval_days, due, streak "
                                  "FROM recall_items WHERE person = ? ORDER BY due", (person,))]

    # ---- personal baseline ----
    def add_outcome(self, person: str, when: date, missed: bool):
        self.conn.execute("INSERT INTO baselines VALUES (?, ?, ?)",
                          (person, when.isoformat(), int(missed)))
        self.conn.commit()

    def outcomes(self, person: str) -> list[tuple[date, bool]]:
        return [(date.fromisoformat(d), bool(m)) for d, m in self.conn.execute(
            "SELECT outcome_date, missed FROM baselines WHERE person = ? ORDER BY outcome_date",
            (person,))]
