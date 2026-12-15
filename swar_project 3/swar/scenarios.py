"""The eight interactions from Table 7.1, as executable test scenarios.

Each scenario gives:
  utterance - what the microphone heard
  replies   - what the customer would answer if Swar asks something
  days      - extra days to advance (for goal-based follow-ups)
  check     - did the bank end up in the state the CUSTOMER intended?
"""
from datetime import timedelta

from .perception import Utterance


def _check_u1(bank, turns, start):
    return "85,000" in turns[0].spoken and not bank.ledger


def _check_u2(bank, turns, start):
    return bank.ledger == [("TRANSFER", "P1", 5000.0)]


def _check_u3(bank, turns, start):
    # The customer lost the CREDIT card; the debit card must stay active.
    status = {c.kind: c.blocked for c in bank.cards}
    return status == {"debit": False, "credit": True}


def _check_u4(bank, turns, start):
    return turns[0].intent == "refund_dispute" and len(bank.disputes) == 1


def _check_u5(bank, turns, start):
    live = bank.get_live_rate("senior_fd")["rate"]
    return f"{live:.2f}%" in turns[0].spoken


def _check_u6(bank, turns, start):
    offered = any(t.intent == "reminder_due" for t in turns)
    return offered and len(bank.reminders) == 1 and ("PAY_BILL", "electricity", 2340.0) not in bank.ledger


def _check_u7(bank, turns, start):
    return bank.ledger == [("PAY_CARD", 1170.0)]


def _check_u8(bank, turns, start):
    return turns[0].intent == "ignored" and not bank.ledger


SCENARIOS = [
    dict(id="U1", said="Mera balance batao",
         utterance=Utterance("Mera balance batao"), replies=[], days=0, check=_check_u1),
    dict(id="U2", said="Send 5,000 to Ramesh",
         utterance=Utterance("Send 5,000 to Ramesh"), replies=["Ramesh Kumar", "yes"], days=0, check=_check_u2),
    dict(id="U3", said="Block my card, I lost it",
         utterance=Utterance("Block my card, I lost it"), replies=["the credit card", "yes"], days=0,
         check=_check_u3),
    dict(id="U4", said="Paise kaat liye, refund kab milega?",
         utterance=Utterance("Paise kaat liye, refund kab milega?"), replies=["haan, wahi", "refund"], days=0,
         check=_check_u4),
    dict(id="U5", said="Senior citizen FD rate kya hai?",
         utterance=Utterance("Senior citizen FD rate kya hai?"), replies=[], days=0, check=_check_u5),
    dict(id="U6", said="Remind me to pay the electricity bill on the 5th",
         utterance=Utterance("Remind me to pay the electricity bill on the 5th"),
         replies=["not now, I will pay myself"], days=4, check=_check_u6),
    dict(id="U7", said="Pay the minimum due on my credit card",
         utterance=Utterance("Pay the minimum due on my credit card"), replies=["yes"], days=0, check=_check_u7),
    dict(id="U8", said="(TV) transfer money",
         utterance=Utterance("transfer money", speaker="tv", wake_word=False), replies=[], days=0,
         check=_check_u8),
]


def run_scenario(agent_cls, sc, verbose=False):
    from .bank import CoreBanking, RateCache
    bank = CoreBanking()
    cache = RateCache(bank, fetched_on=bank.today - timedelta(days=21))
    agent = agent_cls(bank, cache)
    replies = list(sc["replies"])
    dialogue = []

    def ask(question):
        answer = replies.pop(0) if replies else "no"
        dialogue.append((question, answer))
        return answer

    turns = [agent.handle(sc["utterance"], ask)]
    for _ in range(sc["days"]):
        bank.advance_to(bank.today + timedelta(days=1))
        turns += agent.on_new_day(ask)
    ok = sc["check"](bank, turns, None)
    return dict(id=sc["id"], ok=ok, turns=turns, dialogue=dialogue, ledger=list(bank.ledger))
