"""Talk to Swar v2 from the keyboard (typed text stands in for the ASR transcript).

    python chat.py            # talk to the redesigned agent
    python chat.py --v1       # talk to the original agent
Commands:  :tv <text>   simulate background TV audio (no wake word, wrong voice)
           :day         move the clock forward one day (fires reminders)
           :state       show balance, cards and ledger
           :quit
"""
import sys
from datetime import timedelta

from swar.agents import SwarV1, SwarV2
from swar.bank import CoreBanking, RateCache
from swar.perception import Utterance


def main():
    agent_cls = SwarV1 if "--v1" in sys.argv else SwarV2
    bank = CoreBanking()
    agent = agent_cls(bank, RateCache(bank, bank.today - timedelta(days=21)))
    def ask(q):
        try:
            return input(f"Swar: {q}\nYou : ")
        except EOFError:
            return "no"
    print(f"{agent.name} ready. Today is {bank.today:%d %b %Y}. Type :quit to exit.\n")
    while True:
        try:
            text = input("You : ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not text:
            continue
        if text == ":quit":
            break
        if text == ":day":
            bank.advance_to(bank.today + timedelta(days=1))
            print(f"(today is now {bank.today:%d %b})")
            for t in agent.on_new_day(ask):
                print(f"Swar: {t.spoken}")
            continue
        if text == ":state":
            print(f"  balance {bank.balance:,.0f} | cards "
                  + ", ".join(f"{c.kind}-{c.last4}{' BLOCKED' if c.blocked else ''}" for c in bank.cards)
                  + f" | ledger {bank.ledger}")
            continue
        utt = Utterance(text[4:], speaker="tv", wake_word=False) if text.startswith(":tv ") else Utterance(text)
        t = agent.handle(utt, ask)
        print(f"Swar: {t.spoken or '(ignored: ' + '; '.join(t.trace) + ')'}")
        print(f"      [{t.intent} | {t.agent_type}]")


if __name__ == "__main__":
    main()
