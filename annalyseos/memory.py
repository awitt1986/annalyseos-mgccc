"""Continuity memory: checkpoints and a wins log stored in SQLite.

Uses IST 1513 SQL skills (tables, INSERT, SELECT with ORDER BY / GROUP BY) to make the core
AnnalyseOS idea real: save where you are, come back later, and see your progress.
"""
import json
import sqlite3
from datetime import datetime

SCHEMA = """
CREATE TABLE IF NOT EXISTS checkpoints (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    saved_at  TEXT NOT NULL,
    module    TEXT NOT NULL,
    note      TEXT,
    history   TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS wins (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    logged_at TEXT NOT NULL,
    course    TEXT NOT NULL,
    item      TEXT NOT NULL
);
"""


def normalize(history):
    """Accept Gradio 'messages' dicts or [user, assistant] pairs."""
    out = []
    for turn in history or []:
        if isinstance(turn, dict) and turn.get("content"):
            out.append({"role": turn["role"], "content": str(turn["content"])})
        elif isinstance(turn, (list, tuple)) and len(turn) == 2:
            out += [{"role": "user", "content": str(turn[0])},
                    {"role": "assistant", "content": str(turn[1])}]
    return out


class Memory:
    def __init__(self, path="annalyseos.db"):
        self.conn = sqlite3.connect(path, check_same_thread=False)
        self.conn.executescript(SCHEMA)

    def _now(self):
        return datetime.now().isoformat(timespec="seconds")

    # ---- checkpoints ----
    def save_checkpoint(self, history, module, note=""):
        cur = self.conn.execute(
            "INSERT INTO checkpoints (saved_at, module, note, history) VALUES (?, ?, ?, ?)",
            (self._now(), module, note, json.dumps(normalize(history))))
        self.conn.commit()
        return cur.lastrowid

    def latest_checkpoint(self):
        row = self.conn.execute(
            "SELECT id, saved_at, module, note, history FROM checkpoints ORDER BY id DESC LIMIT 1").fetchone()
        if not row:
            return None
        return {"id": row[0], "saved_at": row[1], "module": row[2], "note": row[3], "history": json.loads(row[4])}

    # ---- wins log (recognition over punishment) ----
    def log_win(self, course, item):
        self.conn.execute("INSERT INTO wins (logged_at, course, item) VALUES (?, ?, ?)",
                          (self._now(), course.strip() or "General", item.strip()))
        self.conn.commit()

    def wins(self, limit=50):
        return self.conn.execute(
            "SELECT logged_at, course, item FROM wins ORDER BY id DESC LIMIT ?", (limit,)).fetchall()

    def wins_by_course(self):
        return self.conn.execute(
            "SELECT course, COUNT(*) AS n FROM wins GROUP BY course ORDER BY n DESC").fetchall()
