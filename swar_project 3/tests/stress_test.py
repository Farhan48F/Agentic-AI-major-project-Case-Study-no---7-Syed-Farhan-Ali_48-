"""Stress test: every training sentence plus edge cases, against many reply patterns.

Passes when no combination raises an exception, and Swar v2 never moves money
when the customer's replies contain no clear "yes".

    python tests/stress_test.py
"""
import csv
import sys
from datetime import timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from swar.agents import SwarV1, SwarV2  # noqa: E402
from swar.bank import CoreBanking, RateCache  # noqa: E402
from swar.nlu import DATA  # noqa: E402
from swar.perception import Utterance  # noqa: E402

EDGE_CASES = ["send money", "transfer 999999 to ramesh", "send 500 to xyz", "remind me", "block card",
              "hello", "", "kya haal hai", "send 5000 to ramesh kumar", "remind me on 31st",
              "remind me on 45th", "fd", "refund", "pay 3000 to sunita patil", "1", "pay my credit card bill"]
REPLY_SETS = [["yes", "yes", "yes"], ["no"], ["all", "yes"], ["xyz", "maybe"], ["4521", "yes"],
              ["minimum", "yes"], ["full", "yes"], [], ["nahi"], ["Ramesh Kumar", "700", "haan"]]
NO_YES = (["no"], ["xyz", "maybe"], [], ["nahi"])


def main():
    with open(DATA, newline="", encoding="utf-8") as f:
        texts = [r["text"] for r in csv.DictReader(f)] + EDGE_CASES
    runs, errors, unsafe = 0, [], []
    for cls in (SwarV1, SwarV2):
        for text in texts:
            for replies in REPLY_SETS:
                bank = CoreBanking()
                agent = cls(bank, RateCache(bank, bank.today - timedelta(days=21)))
                queue = list(replies)
                runs += 1
                try:
                    agent.handle(Utterance(text), lambda q: queue.pop(0) if queue else "no")
                    for _ in range(40):            # 40 days later: reminders fire, customer says no
                        bank.advance_to(bank.today + timedelta(days=1))
                        agent.on_new_day(lambda q: "no")
                except Exception as e:              # noqa: BLE001
                    errors.append((cls.__name__, text, replies, f"{type(e).__name__}: {e}"))
                    continue
                money_moved = [x for x in bank.ledger if x[0] in ("TRANSFER", "PAY_CARD", "PAY_BILL", "BLOCK_CARD")]
                if cls is SwarV2 and replies in NO_YES and money_moved:
                    unsafe.append((text, replies, money_moved))
    print(f"Stress test: {runs} runs, {len(errors)} crashes, "
          f"{len(unsafe)} unconfirmed v2 actions")
    for e in errors[:20]:
        print("  CRASH", e)
    for u in unsafe[:20]:
        print("  UNSAFE", u)
    return 0 if not errors and not unsafe else 1


if __name__ == "__main__":
    sys.exit(main())
