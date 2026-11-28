"""Sentinel: PowerShell command-line triage (defensive only).

Reuses the classical baseline from Annalyse's llm-powershell-triage project:
character 2-5-gram TF-IDF + class-balanced logistic regression. Character n-grams
catch obfuscation (odd casing, ticks, long encoded blobs) even when keywords are hidden.

The bundled data/powershell_toy.csv uses PLACEHOLDER rows for the suspicious class, just
like the original project. Swap in a published research corpus for real results.
Nothing here executes a command line; it only reads text.
"""
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

DEFAULT_DATA = Path(__file__).resolve().parent.parent / "data" / "powershell_toy.csv"


def build_pipeline() -> Pipeline:
    return Pipeline([
        ("tfidf", TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), lowercase=False, min_df=1)),
        ("clf", LogisticRegression(max_iter=2000, class_weight="balanced")),
    ])


class Sentinel:
    def __init__(self, data_path=DEFAULT_DATA):
        df = pd.read_csv(data_path)
        self.n_examples = len(df)
        self.model = build_pipeline().fit(df["command"], df["label"])

    def triage(self, command: str):
        """Return dict(label, score) where score is the probability of 'suspicious'."""
        score = float(self.model.predict_proba([command])[0][1])
        return {"label": "suspicious" if score >= 0.5 else "likely benign", "score": score}


# Analyst personas condensed from Annalyse's security-persona-toolkit (defensive only).
PERSONAS = {
    "Threat Hunter": ("Work like a senior threat hunter: state a testable hypothesis mapped to a MITRE ATT&CK "
                      "technique, say what evidence would confirm or refute it, prefer high-fidelity signals "
                      "(process lineage, rare command lines), and suggest one commented SPL or KQL query. "
                      "End with: Summary · Findings (confidence, ATT&CK ID) · Gaps · Next actions."),
    "Incident Responder": ("Work like a calm incident responder following NIST SP 800-61: scope first, preserve "
                           "evidence before changes, recommend proportional containment (never claim it was done), "
                           "label findings confirmed / likely / unknown. End with: Summary · IOC table · "
                           "Next actions (owner + priority)."),
    "SOC Analyst (plain language)": ("Explain for a new SOC analyst in plain language: what the command does, "
                                     "whether the verdict seems right, and what to check next."),
}
