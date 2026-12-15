"""Measure intent-recognition accuracy (PEAS performance measure 2).

Leave-one-out evaluation on data/intents.csv: each sentence is held out,
the Naive Bayes model is trained on the rest, then asked to classify it.
The keyword rules of Swar v1 are scored on the same sentences.

    python evaluate_nlu.py
"""
import csv
import tempfile
from collections import Counter, defaultdict
from pathlib import Path

from swar.nlu import DATA, KeywordNLU, NaiveBayesNLU


def load():
    with open(DATA, newline="", encoding="utf-8") as f:
        return [(r["intent"], r["text"]) for r in csv.DictReader(f)]


def leave_one_out(rows):
    preds = []
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "train.csv"
        for i, (gold, text) in enumerate(rows):
            with open(path, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["intent", "text"])
                w.writerows(r for j, r in enumerate(rows) if j != i)
            pred, conf = NaiveBayesNLU(path).predict(text)
            preds.append((gold, pred, conf, text))
    return preds


def report(name, preds, labels):
    correct = sum(g == p for g, p, *_ in preds)
    print(f"\n{name}: {correct}/{len(preds)} correct = {100 * correct / len(preds):.1f}%")
    per = defaultdict(Counter)
    for g, p, *_ in preds:
        per[g][p] += 1
    width = max(len(l) for l in labels) + 2
    print("Confusion matrix (rows = true intent, columns = predicted)")
    print(" " * width + "".join(f"{l[:8]:>9}" for l in labels))
    for g in labels:
        print(f"{g:<{width}}" + "".join(f"{per[g][p]:>9}" for p in labels))
    wrong = [(g, p, t) for g, p, _, t in preds if g != p]
    if wrong:
        print("Misclassified:")
        for g, p, t in wrong:
            print(f"  '{t}'  true={g}  predicted={p}")


def main():
    rows = load()
    labels = sorted({g for g, _ in rows}) + ["unknown"]
    nb = leave_one_out(rows)
    kw = KeywordNLU()
    kw_preds = [(g, kw.predict(t)[0], 1.0, t) for g, t in rows]
    report("Swar v1 keyword rules", kw_preds, labels)
    report("Swar v2 Naive Bayes (leave-one-out)", nb, labels)
    low = [p for p in nb if p[2] < 0.60]
    print(f"\nv2 would ask a clarifying question on {len(low)} of {len(nb)} sentences (confidence < 0.60).")


if __name__ == "__main__":
    main()
