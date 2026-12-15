"""Natural-language understanding: intent detection + slot extraction.

KeywordNLU  - Swar v1: first matching keyword wins (simple reflex).
NaiveBayesNLU - Swar v2: learned from labelled Hinglish data, returns a
                confidence so the agent can ask when it is unsure.
"""
import csv
import math
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data" / "intents.csv"


# Hinglish spelling variants collapsed to one form, so the model sees them as the same word.
NORMALISE = {
    "paisa": "paise", "paiso": "paise", "pese": "paise", "rupaye": "rupees", "rupee": "rupees",
    "rs": "rupees", "kaat": "kat", "kata": "kat", "kate": "kat", "kaate": "kat", "katgaye": "kat",
    "deducted": "kat", "debited": "kat", "charged": "kat", "byaj": "byaaj", "intrest": "interest",
    "ramesh": "<name>", "sunita": "<name>", "brother": "<name>",
}


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [("<num>" if w.isdigit() else NORMALISE.get(w, w)) for w in words]


def features(text):
    """Words plus adjacent word pairs (bigrams), e.g. 'paise kat', 'credit card'."""
    toks = tokenize(text)
    return toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:])]


# ---------------------------------------------------------------- v1
class KeywordNLU:
    """Ordered keyword rules. Reproduces the U4 failure: 'paise' -> balance."""

    RULES = [
        (("balance", "paise", "paisa"), "balance"),
        (("block",), "block_card"),
        (("send", "transfer", "bhejo"), "transfer"),
        (("rate",), "product_rate"),
        (("remind",), "reminder"),
        (("credit", "card"), "pay_card"),
    ]

    def predict(self, text):
        toks = set(tokenize(text))
        for keywords, intent in self.RULES:
            if intent == "pay_card":
                if {"pay"} <= toks and "credit" in toks:
                    return intent, 1.0
                continue
            if any(k in toks for k in keywords):
                return intent, 1.0
        return "unknown", 0.0


# ---------------------------------------------------------------- v2
class NaiveBayesNLU:
    """Multinomial Naive Bayes, written from scratch (no external libraries)."""

    def __init__(self, path=DATA, alpha=1.0):
        self.alpha = alpha
        self.word_counts = defaultdict(Counter)
        self.class_counts = Counter()
        self.vocab = set()
        with open(path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                self.learn(row["text"], row["intent"])

    def learn(self, text, intent):
        """Add one labelled example (also used for online learning from logs)."""
        toks = features(text)
        self.class_counts[intent] += 1
        self.word_counts[intent].update(toks)
        self.vocab.update(toks)

    def scores(self, text):
        toks = [t for t in features(text) if t in self.vocab]
        total = sum(self.class_counts.values())
        V = len(self.vocab)
        logp = {}
        for c in self.class_counts:
            n_c = sum(self.word_counts[c].values())
            lp = math.log(self.class_counts[c] / total)
            for t in toks:
                lp += math.log((self.word_counts[c][t] + self.alpha) / (n_c + self.alpha * V))
            logp[c] = lp
        m = max(logp.values())
        exp = {c: math.exp(v - m) for c, v in logp.items()}
        z = sum(exp.values())
        return sorted(((c, v / z) for c, v in exp.items()), key=lambda x: -x[1])

    def predict(self, text):
        best, conf = self.scores(text)[0]
        return best, conf


# ---------------------------------------------------------------- slots
NUM_WORDS = {"hazaar": 1000, "thousand": 1000}


def extract_amount(text):
    m = re.search(r"(\d[\d,]*)", text)
    return float(m.group(1).replace(",", "")) if m else None


def extract_payee(text):
    m = re.search(r"\bto\s+([a-z]+(?:\s+[a-z]+)?)", text.lower())
    if m:
        return m.group(1).split()[0]
    m = re.search(r"([a-z]+)\s+ko\b", text.lower())
    return m.group(1) if m else None


def extract_day(text, today: date):
    """Return the next date matching '5th', '10 tarikh', 'tomorrow'/'kal', or None."""
    t = text.lower()
    toks = set(tokenize(t))
    if toks & {"tomorrow", "kal"}:
        return today + timedelta(days=1)
    if toks & {"parso", "parson"}:
        return today + timedelta(days=2)
    m = re.search(r"\b(\d{1,2})(?:st|nd|rd|th)?\b", t)
    if not m:
        return None
    d = int(m.group(1))
    year, month = today.year, today.month
    if d <= today.day:
        month += 1
        if month == 13:
            month, year = 1, year + 1
    try:
        return date(year, month, d)
    except ValueError:          # e.g. "45th", or "31st" in a 30-day month
        return None


def extract_reminder_text(text):
    """'Remind me to pay the electricity bill on the 5th' -> 'pay the electricity bill'."""
    t = text.lower().strip(" .?!")
    t = re.sub(r"^(please\s+)?(remind me|set (a )?reminder|reminder lagao)\b\s*", "", t)
    t = re.sub(r"^(tomorrow|kal|parso)\b\s*", "", t)
    t = re.sub(r"^(to|about|for)\b\s*", "", t)
    t = re.sub(r"\s*(on the|on|by)?\s*\b\d{1,2}(st|nd|rd|th)?\b.*$", "", t)
    t = re.sub(r"\b(tomorrow|kal|parso|mujhe|yaad dilana|tarikh|ko)\b", "", t)
    t = " ".join(t.split())
    return t or "your reminder"


BILLERS = ("electricity", "gas", "phone", "mobile", "water", "broadband")


def extract_biller(text):
    t = text.lower()
    return next((b for b in BILLERS if b in t), None)


def extract_amount_type(text):
    t = text.lower()
    if "minimum" in t or "min due" in t:
        return "minimum"
    if any(w in t for w in ("full", "total", "outstanding", "clear")):
        return "full"
    return None


def extract_product(text):
    return "senior_fd" if "senior" in text.lower() else "regular_fd"
