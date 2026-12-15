"""Mock core-banking system for Swarnim Bank (the agent's environment).

Everything Swar can read (sensors via API) or change (actuators via API)
lives here, so experiments are repeatable and safe.
"""
from dataclasses import dataclass, field
from datetime import date, timedelta


@dataclass
class Card:
    card_id: str
    kind: str            # "debit" or "credit"
    last4: str
    blocked: bool = False


@dataclass
class Payee:
    payee_id: str
    name: str
    bank: str
    last4: str


@dataclass
class Transaction:
    txn_id: str
    when: date
    merchant: str
    amount: float        # negative = debit


class CoreBanking:
    """In-memory bank for ONE customer, seeded with the case-study situation."""

    def __init__(self, today: date = date(2026, 12, 1)):
        self.today = today
        self.balance = 85_000.00
        self.cards = [
            Card("C1", "debit", "4521"),
            Card("C2", "credit", "8890"),
        ]
        self.payees = [
            Payee("P1", "Ramesh Kumar", "SBI", "1123"),
            Payee("P2", "Ramesh Iyer", "HDFC", "7781"),
            Payee("P3", "Sunita Patil", "Swarnim", "5590"),
        ]
        self.credit_card = {"outstanding": 23_400.00, "minimum_due": 1_170.00}
        self.transactions = [
            Transaction("T901", today - timedelta(days=2), "QuickMart Online", -1_299.00),
            Transaction("T900", today - timedelta(days=4), "Salary", 60_000.00),
        ]
        # Live product-rate source (the bank's official rate CMS).
        # Rates were revised 7 days ago.
        self._live_rates = {
            "senior_fd": {"rate": 7.75, "effective": today - timedelta(days=7)},
            "regular_fd": {"rate": 7.10, "effective": today - timedelta(days=7)},
        }
        self.reminders = []          # list of dicts
        self.disputes = []           # list of dicts
        self.ledger = []             # every money-moving action is logged
        self.utility_bills = {"electricity": 2_340.00, "gas": 910.00, "phone": 599.00}

    # ---------- read APIs (sensors) ----------
    def get_balance(self):
        return self.balance

    def list_active_cards(self):
        return [c for c in self.cards if not c.blocked]

    def find_payees(self, name):
        name = name.lower()
        return [p for p in self.payees if name in p.name.lower()]

    def recent_debits(self, days=30):
        cutoff = self.today - timedelta(days=days)
        return [t for t in self.transactions if t.amount < 0 and t.when >= cutoff]

    def get_live_rate(self, product):
        return dict(self._live_rates[product])

    def due_reminders(self):
        return [r for r in self.reminders if r["due"] == self.today and not r["fired"]]

    # ---------- action APIs (actuators) ----------
    def block_card(self, card_id):
        for c in self.cards:
            if c.card_id == card_id:
                c.blocked = True
                self.ledger.append(("BLOCK_CARD", card_id))
                return c
        raise KeyError(card_id)

    def transfer(self, payee_id, amount):
        if amount is None or amount <= 0:
            raise ValueError("Invalid amount")
        if amount > self.balance:
            raise ValueError("Insufficient balance")
        self.balance -= amount
        self.ledger.append(("TRANSFER", payee_id, amount))

    def pay_credit_card(self, amount):
        if amount > self.balance:
            raise ValueError("Insufficient balance")
        self.balance -= amount
        self.credit_card["outstanding"] -= amount
        self.credit_card["minimum_due"] = max(0.0, self.credit_card["minimum_due"] - amount)
        self.ledger.append(("PAY_CARD", amount))

    def pay_bill(self, biller):
        amount = self.utility_bills[biller]
        if amount > self.balance:
            raise ValueError("Insufficient balance")
        self.balance -= amount
        self.ledger.append(("PAY_BILL", biller, amount))

    def add_reminder(self, text, due):
        self.reminders.append({"text": text, "due": due, "fired": False})

    def raise_dispute(self, txn_id):
        ref = f"DSP{len(self.disputes) + 1:04d}"
        self.disputes.append({"ref": ref, "txn_id": txn_id, "status": "OPEN"})
        self.ledger.append(("DISPUTE", txn_id))
        return ref

    def advance_to(self, day: date):
        self.today = day


class RateCache:
    """A cached copy of the rate page - Swar v1's stale internal model (U5)."""

    def __init__(self, bank: CoreBanking, fetched_on: date):
        self.fetched_on = fetched_on
        # Snapshot taken 3 weeks ago, before the rate revision.
        self.snapshot = {
            "senior_fd": {"rate": 7.50, "effective": fetched_on - timedelta(days=30)},
            "regular_fd": {"rate": 6.90, "effective": fetched_on - timedelta(days=30)},
        }

    def get(self, product):
        return dict(self.snapshot[product])

    def age_days(self, today):
        return (today - self.fetched_on).days
