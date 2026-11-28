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
