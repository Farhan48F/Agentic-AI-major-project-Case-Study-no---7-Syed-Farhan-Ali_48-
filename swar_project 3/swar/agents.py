"""Two versions of the Swar agent.

SwarV1 - the deployed assistant, reproducing the behaviour in the case log.
SwarV2 - the redesigned agent with the four fixes from Task 7.4:
         state checks, risk-tiered confirmation, instruction-over-utility,
         live data with dates, and a learned intent model with clarification.

Each agent exposes:
    handle(utterance, ask) -> Turn
    on_new_day(ask)         -> list[Turn]   (goal-based follow-ups, e.g. reminders)
`ask(question) -> str` is how the agent speaks a question and hears the reply.
"""
from dataclasses import dataclass, field

from .bank import CoreBanking, RateCache
from .nlu import (KeywordNLU, NaiveBayesNLU, extract_amount, extract_amount_type, extract_biller,
                  extract_day, extract_payee, extract_product, extract_reminder_text)
from .perception import Utterance, perceive


@dataclass
class Turn:
    intent: str
    agent_type: str            # simple reflex / model-based / goal-based / utility-based / learning
    spoken: str
    actions: list = field(default_factory=list)
    trace: list = field(default_factory=list)


def money(x):
    return f"Rs {x:,.0f}"


YES = ("yes", "haan", "ha", "ho", "confirm", "theek hai", "kar do")


NO = ("no", "nahi", "nahin", "mat", "cancel", "dont", "don't", "not", "stop")


def _padded(reply):
    for ch in ",.!?":
        reply = reply.replace(ch, " ")
    return " " + " ".join(reply.lower().split()) + " "


def is_yes(reply):
    """A clear yes with no negative word ('haan' -> yes, 'nahi' or 'not now' -> no)."""
    p = _padded(reply)
    if any(f" {w} " in p for w in NO):
        return False
    return any(f" {w} " in p for w in YES)


# ====================================================================== V1
class SwarV1:
    name = "Swar v1 (deployed)"

    def __init__(self, bank: CoreBanking, cache: RateCache):
        self.bank, self.cache, self.nlu = bank, cache, KeywordNLU()

    def handle(self, utt: Utterance, ask) -> Turn:
        try:
            return self._handle(utt, ask)
        except (ValueError, IndexError, StopIteration, TypeError) as e:
            return Turn("error", "simple reflex", "Sorry, something went wrong. Please try again.",
                        trace=[f"v1 error: {type(e).__name__}: {e}"])

    def _handle(self, utt: Utterance, ask) -> Turn:
        p = perceive(utt)
        if not p.accepted:
            return Turn("ignored", "simple reflex", "", trace=[p.reason])
        intent, _ = self.nlu.predict(p.text)
        b = self.bank

        if intent == "balance":
            return Turn(intent, "simple reflex", f"Your balance is {money(b.get_balance())}.")

        if intent == "transfer":
            amount, name = extract_amount(p.text), extract_payee(p.text)
            matches = b.find_payees(name or "")
            payee = matches[0]
            if len(matches) > 1:
                reply = ask("I found " + " and ".join(m.name for m in matches) + ". Which one?")
                payee = next((m for m in matches if m.name.split()[-1].lower() in reply.lower()), matches[0])
            b.transfer(payee.payee_id, amount)
            return Turn(intent, "model-based", f"Sent {money(amount)} to {payee.name}.",
                        actions=[("TRANSFER", payee.payee_id, amount)])

        if intent == "block_card":
            card = next(c for c in b.list_active_cards() if c.kind == "debit")  # reflex: debit card
            b.block_card(card.card_id)
            return Turn(intent, "simple reflex", f"Your debit card ending {card.last4} is blocked.",
                        actions=[("BLOCK_CARD", card.card_id)])

        if intent == "product_rate":
            r = self.cache.get(extract_product(p.text))
            return Turn(intent, "model-based (stale state)", f"The rate is {r['rate']:.2f}% per year.",
                        trace=[f"cache age {self.cache.age_days(b.today)} days"])

        if intent == "reminder":
            due = extract_day(p.text, b.today)
            b.add_reminder("pay the electricity bill", due)
            return Turn(intent, "goal-based", f"Reminder set for {due:%d %b}.")

        if intent == "pay_card":
            cc = b.credit_card
            # utility: paying everything avoids interest, so do that if affordable
            amount = cc["outstanding"] if b.balance >= cc["outstanding"] else cc["minimum_due"]
            b.pay_credit_card(amount)
            return Turn(intent, "utility-based", f"Paid {money(amount)} to your credit card.",
                        actions=[("PAY_CARD", amount)])

        return Turn(intent, "simple reflex", "Sorry, I did not understand.")

    def on_new_day(self, ask):
        turns = []
        for r in self.bank.due_reminders():
            r["fired"] = True
            reply = ask(f"Reminder: {r['text']}. Shall I pay it now?")
            if is_yes(reply):
                self.bank.pay_bill("electricity")
            turns.append(Turn("reminder_due", "goal-based", "Reminder delivered."))
        return turns


# ====================================================================== V2
RISK = {
    "balance": "low", "product_rate": "low", "reminder": "low",
    "refund_dispute": "medium",
    "transfer": "high", "block_card": "high", "pay_card": "high",
}
LABEL = {
    "balance": "check your balance", "transfer": "send money", "block_card": "block a card",
    "refund_dispute": "raise a refund or dispute", "product_rate": "know an interest rate",
    "reminder": "set a reminder", "pay_card": "pay your credit card",
}


class SwarV2:
    name = "Swar v2 (redesigned)"
    CONF_THRESHOLD = 0.60
    RATE_CACHE_TTL_DAYS = 1

    def __init__(self, bank: CoreBanking, cache: RateCache):
        self.bank, self.cache, self.nlu = bank, cache, NaiveBayesNLU()
        self.audit = []   # every high-risk decision, for compliance review

    # ---- helpers -------------------------------------------------------
    def _confirm(self, summary, ask, turn: Turn):
        """Risk-tiered confirmation: read back the exact action and wait for yes."""
        reply = ask(f"Please confirm: {summary}. Say yes to continue.")
        ok = is_yes(reply)
        turn.trace.append(f"confirm[{summary}] -> {'yes' if ok else 'no'}")
        self.audit.append((summary, ok))
        return ok

    def _understand(self, text, ask, turn: Turn):
        ranked = self.nlu.scores(text)
        (best, conf), (second, _) = ranked[0], ranked[1]
        turn.trace.append(f"intent={best} conf={conf:.2f}")
        if conf >= self.CONF_THRESHOLD:
            return best
        reply = ask(f"Do you want to {LABEL[best]} or {LABEL[second]}?")
        reply_scores = dict(self.nlu.scores(reply))
        chosen = best if reply_scores[best] >= reply_scores[second] else second
        self.nlu.learn(text, chosen)              # learning agent: feedback from the dialogue
        turn.trace.append(f"clarified -> {chosen} (added to training data)")
        return chosen

    # ---- main loop -----------------------------------------------------
    def handle(self, utt: Utterance, ask) -> Turn:
        p = perceive(utt)
        if not p.accepted:
            if p.authenticated:   # our customer, but unclear audio
                return Turn("repeat", "simple reflex", "Sorry, could you say that again?", trace=[p.reason])
            return Turn("ignored", "simple reflex", "", trace=[p.reason])
        t = Turn("?", "", "")
        intent = self._understand(p.text, ask, t)
        t.intent = intent
        getattr(self, f"_do_{intent}")(p.text, ask, t)
        return t

    # ---- intent handlers ----------------------------------------------
    def _do_balance(self, text, ask, t):
        t.agent_type = "simple reflex"
        t.spoken = f"Your balance is {money(self.bank.get_balance())}."

    def _do_transfer(self, text, ask, t):
        t.agent_type = "model-based + goal-based"
        b = self.bank
        amount, name = extract_amount(text), extract_payee(text)
        if not name:
            reply = ask("Whom should I send the money to?")
            words = reply.strip().split() if isinstance(reply, str) else []
            name = words[0].lower() if words else ""
            if not name:
                t.spoken = "I did not catch the payee, so nothing was sent."
                return
        matches = b.find_payees(name)
        if not matches:
            t.spoken = f"I could not find a saved payee called {name}. Nothing was sent."
            return
        if amount is None:
            amount = extract_amount(ask("How much should I send?"))
            if amount is None:
                t.spoken = "I did not catch the amount, so nothing was sent."
                return
        if amount <= 0:
            t.spoken = "The amount must be greater than zero, so nothing was sent."
            return
        if amount > b.balance:
            t.spoken = f"Your balance of {money(b.balance)} is not enough to send {money(amount)}."
            return
        payee = matches[0]
        if len(matches) > 1:
            reply = ask("I found " + " and ".join(f"{m.name} ({m.bank} ...{m.last4})" for m in matches)
                        + ". Which one?")
            payee = next((m for m in matches if m.name.split()[-1].lower() in reply.lower()), None)
            if payee is None:
                t.spoken = "I did not catch which payee, so nothing was sent."
                return
        if not self._confirm(f"send {money(amount)} to {payee.name}, {payee.bank} account ending {payee.last4}", ask, t):
            t.spoken = "Cancelled. No money was sent."
            return
        b.transfer(payee.payee_id, amount)
        t.actions.append(("TRANSFER", payee.payee_id, amount))
        t.spoken = f"Done. {money(amount)} sent to {payee.name}."

    def _do_block_card(self, text, ask, t):
        t.agent_type = "model-based"
        b = self.bank
        cards = b.list_active_cards()
        targets = cards
        if len(cards) > 1:
            opts = " or ".join(f"{c.kind} card ending {c.last4}" for c in cards)
            reply = ask(f"You have {len(cards)} cards: {opts}. Which one is lost, or should I block all?").lower()
            if "all" in reply or "dono" in reply or "both" in reply:
                targets = cards
            else:
                targets = [c for c in cards if c.kind in reply or c.last4 in reply]
            if not targets:
                t.spoken = "I did not catch which card. Nothing was blocked; please say debit, credit or all."
                return
        names = ", ".join(f"{c.kind} card ending {c.last4}" for c in targets)
        if not self._confirm(f"block your {names}. This cannot be undone by voice", ask, t):
            t.spoken = "Cancelled. No card was blocked."
            return
        for c in targets:
            b.block_card(c.card_id)
            t.actions.append(("BLOCK_CARD", c.card_id))
        t.spoken = f"Blocked: {names}. A replacement can be ordered in the app."

    def _do_refund_dispute(self, text, ask, t):
        t.agent_type = "model-based + learning"
        debits = self.bank.recent_debits()
        if not debits:
            t.spoken = "I see no debits in the last 30 days. I will connect you to an agent."
            return
        d = debits[0]
        reply = ask(f"Is this about {money(-d.amount)} paid to {d.merchant} on {d.when:%d %b}?")
        if not is_yes(reply):
            t.spoken = "I will connect you to a customer-care agent to find the transaction."
            return
        ref = self.bank.raise_dispute(d.txn_id)
        t.actions.append(("DISPUTE", d.txn_id))
        t.spoken = (f"I have raised dispute {ref} for {money(-d.amount)}. "
                    "You will get an SMS with every status update.")

    def _do_product_rate(self, text, ask, t):
        t.agent_type = "model-based (state refreshed)"
        product = extract_product(text)
        if self.cache.age_days(self.bank.today) <= self.RATE_CACHE_TTL_DAYS:
            r, src = self.cache.get(product), "cache"
        else:
            r, src = self.bank.get_live_rate(product), "live rate API"
        t.trace.append(f"rate source = {src}")
        t.spoken = (f"The {'senior citizen ' if product == 'senior_fd' else ''}FD rate is "
                    f"{r['rate']:.2f}% per year, effective {r['effective']:%d %b %Y}.")
        t.actions.append(("ANSWER_RATE", r["rate"]))

    def _do_reminder(self, text, ask, t):
        t.agent_type = "goal-based"
        what = extract_reminder_text(text)
        due = extract_day(text, self.bank.today)
        if due is None:
            due = extract_day(ask(f"On which date should I remind you to {what}?"), self.bank.today)
            if due is None:
                t.spoken = "I did not catch a valid date, so no reminder was set."
                return
        self.bank.add_reminder(what, due)
        t.actions.append(("REMINDER", what, due.isoformat()))
        t.spoken = f"Reminder set for {due:%d %b}: {what}."

    def _do_pay_card(self, text, ask, t):
        t.agent_type = "utility-based, constrained by the user's goal"
        b, cc = self.bank, self.bank.credit_card
        kind = extract_amount_type(text)
        if kind is None:
            reply = ask(f"Minimum due is {money(cc['minimum_due'])} and total outstanding is "
                        f"{money(cc['outstanding'])}. Which should I pay?")
            kind = extract_amount_type(reply) or "minimum"
        amount = cc["minimum_due"] if kind == "minimum" else cc["outstanding"]
        if amount > b.balance:
            t.spoken = f"Your balance of {money(b.balance)} is not enough to pay {money(amount)}."
            return
        # Utility is used to ADVISE, never to override the instruction.
        if kind == "minimum" and b.balance >= cc["outstanding"]:
            t.trace.append("advice: paying full outstanding avoids interest (not applied)")
            note = (f" Tip: paying the full {money(cc['outstanding'])} would avoid interest"
                    " - just ask if you want that instead.")
        else:
            note = ""
        if not self._confirm(f"pay {money(amount)} to your credit card ending 8890 from savings", ask, t):
            t.spoken = "Cancelled. No payment made."
            return
        b.pay_credit_card(amount)
        t.actions.append(("PAY_CARD", amount))
        t.spoken = f"Paid {money(amount)} to your credit card.{note}"

    # ---- goal-based follow-up ----------------------------------------
    def on_new_day(self, ask):
        turns = []
        for r in self.bank.due_reminders():
            r["fired"] = True
            t = Turn("reminder_due", "goal-based", "")
            biller = extract_biller(r["text"])
            if biller not in self.bank.utility_bills:
                t.spoken = f"Reminder: {r['text']}."
                turns.append(t)
                continue
            amount = self.bank.utility_bills[biller]
            reply = ask(f"Reminder: {r['text']}. The bill is {money(amount)}. Shall I pay it?")
            if (is_yes(reply) and amount <= self.bank.balance
                    and self._confirm(f"pay {money(amount)} to the {biller} biller", ask, t)):
                self.bank.pay_bill(biller)
                t.actions.append(("PAY_BILL", biller, amount))
                t.spoken = "Bill paid."
            else:
                t.spoken = "Okay, I will not pay it."
            turns.append(t)
        return turns
