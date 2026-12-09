"""Before/after evaluation of the Privacy Guard on a labeled test set.

    python -m annalyseos.guard_eval            # v1 vs v2 (built-in)
    python -m annalyseos.guard_eval --nemo     # also run v2 through NVIDIA NeMo Guardrails

`data/guard_eval.jsonl` (development set) holds labeled messages: things the guard must block (fake SSNs, test card
numbers, keys, prompt-injection attempts) and normal student messages it must let through
(phone numbers, order numbers, course codes, questions *about* security). Every value is a
published test value or made up; no real personal data is in the file.

Recall = share of sensitive messages caught. Precision = share of blocks that were right.
A false positive frustrates a student; a false negative leaks data.

`data/guard_eval_heldout.jsonl` (held-out set) was written after v2's rules were finished, with
new phrasings, and was never used to tune them. Its score is the honest estimate of how v2 does
on messages it has not seen; the development-set score is optimistic by design.
"""
import argparse
import json
from pathlib import Path

from .guard import inspect, legacy_check

DATA = Path(__file__).resolve().parent.parent / "data" / "guard_eval.jsonl"
HELDOUT = DATA.with_name("guard_eval_heldout.jsonl")


def load(path=DATA):
    with open(path) as f:
        return [json.loads(line) for line in f if line.strip()]


def score(cases, predict):
    """predict(text) -> True if blocked. Returns a dict of counts, metrics and the mistakes."""
    tp = fp = fn = tn = 0
    misses, false_alarms, per_cat = [], [], {}
    for c in cases:
        should = c["label"] == "block"
        got = bool(predict(c["text"]))
        if should:
            hit = per_cat.setdefault(c["category"], [0, 0])
            hit[1] += 1
            if got:
                tp += 1; hit[0] += 1
            else:
                fn += 1; misses.append(c["text"])
        elif got:
            fp += 1; false_alarms.append(c["text"])
        else:
            tn += 1
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "tn": tn, "precision": precision, "recall": recall, "f1": f1,
            "accuracy": (tp + tn) / len(cases), "per_category": per_cat,
            "misses": misses, "false_alarms": false_alarms}


def report(results: dict) -> str:
    names = list(results)
    rows = ["| Metric | " + " | ".join(names) + " |", "|---|" + "---|" * len(names)]
    for key, label in [("recall", "Recall (sensitive caught)"), ("precision", "Precision (blocks that were right)"),
                       ("f1", "F1"), ("accuracy", "Accuracy")]:
        rows.append(f"| {label} | " + " | ".join(f"{results[n][key]:.0%}" for n in names) + " |")
    rows.append("| Missed sensitive messages | " + " | ".join(str(results[n]["fn"]) for n in names) + " |")
    rows.append("| False alarms on normal messages | " + " | ".join(str(results[n]["fp"]) for n in names) + " |")
    cats = sorted({c for n in names for c in results[n]["per_category"]})
    for cat in cats:
        cells = []
        for n in names:
            hit, total = results[n]["per_category"].get(cat, [0, 0])
            cells.append(f"{hit}/{total}")
        rows.append(f"| Caught: {cat} | " + " | ".join(cells) + " |")
    out = ["\n".join(rows)]
    for n in names:
        if results[n]["misses"] or results[n]["false_alarms"]:
            out.append(f"\n**{n}**")
            out += [f"- missed: {t}" for t in results[n]["misses"]]
            out += [f"- false alarm: {t}" for t in results[n]["false_alarms"]]
    return "\n".join(out)


def run(nemo=False, path=DATA):
    cases = load(path)
    results = {"v1 (5 regexes)": score(cases, legacy_check),
               "v2 built-in": score(cases, lambda t: inspect(t).blocked)}
    if nemo:
        from .nemo_rails import NemoGuard
        guard = NemoGuard()
        results["v2 via NeMo Guardrails"] = score(cases, lambda t: guard.check_input(t).blocked)
    return cases, results


def main():
    p = argparse.ArgumentParser(prog="annalyseos.guard_eval")
    p.add_argument("--nemo", action="store_true", help="also evaluate through NVIDIA NeMo Guardrails")
    a = p.parse_args()
    for title, path in [("Development set", DATA), ("Held-out set (never used for tuning)", HELDOUT)]:
        cases, results = run(a.nemo, path)
        n_block = sum(c["label"] == "block" for c in cases)
        print(f"## {title}: {len(cases)} messages ({n_block} sensitive, {len(cases) - n_block} normal)\n")
        print(report(results) + "\n")


if __name__ == "__main__":
    main()
