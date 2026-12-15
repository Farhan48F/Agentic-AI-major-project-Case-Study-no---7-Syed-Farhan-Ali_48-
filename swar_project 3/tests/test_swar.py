"""Unit tests for the Swar practical project.   Run:  python -m unittest -v"""
import unittest
from datetime import timedelta

from swar.agents import SwarV1, SwarV2
from swar.bank import CoreBanking, RateCache
from swar.nlu import NaiveBayesNLU
from swar.perception import Utterance
from swar.scenarios import SCENARIOS, run_scenario


def fresh(agent_cls):
    bank = CoreBanking()
    return bank, agent_cls(bank, RateCache(bank, bank.today - timedelta(days=21)))


def scripted(*answers):
    answers = list(answers)
    asked = []

    def ask(q):
        asked.append(q)
        return answers.pop(0) if answers else "no"
    ask.asked = asked
    return ask


class TestCaseLog(unittest.TestCase):
    def test_v1_reproduces_case_success_rate(self):
        ok = [run_scenario(SwarV1, sc)["ok"] for sc in SCENARIOS]
        self.assertEqual(sum(ok), 4)                       # 4/8 = 50%, as in the case
        failed = {sc["id"] for sc, o in zip(SCENARIOS, ok) if not o}
        self.assertEqual(failed, {"U3", "U4", "U5", "U7"})

    def test_v2_passes_whole_log(self):
        for sc in SCENARIOS:
            with self.subTest(sc["id"]):
                self.assertTrue(run_scenario(SwarV2, sc)["ok"])


class TestSafety(unittest.TestCase):
    def test_high_risk_action_needs_confirmation(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("Send 2000 to Sunita"), scripted("no"))
        self.assertEqual(bank.ledger, [])                  # customer said no -> nothing moved

    def test_card_block_cancel(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("Block my card"), scripted("debit", "no"))
        self.assertFalse(any(c.blocked for c in bank.cards))

    def test_block_all_cards(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("mera card kho gaya block karo"), scripted("dono block karo", "haan"))
        self.assertTrue(all(c.blocked for c in bank.cards))

    def test_stranger_voice_ignored_even_with_wake_word(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("transfer 5000 to Ramesh", speaker="stranger"), scripted("yes", "yes"))
        self.assertEqual(t.intent, "ignored")
        self.assertEqual(bank.ledger, [])

    def test_low_asr_confidence_asks_to_repeat(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("bl.. ca..", asr_confidence=0.3), scripted())
        self.assertEqual(t.intent, "repeat")

    def test_instruction_beats_utility(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("Pay the minimum due on my credit card"), scripted("yes"))
        self.assertEqual(bank.ledger, [("PAY_CARD", 1170.0)])

    def test_full_payment_when_asked(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("pay full outstanding on credit card"), scripted("yes"))
        self.assertEqual(bank.ledger, [("PAY_CARD", 23400.0)])


class TestLearning(unittest.TestCase):
    def test_refund_phrase_not_balance(self):
        intent, conf = NaiveBayesNLU().predict("Paise kaat liye, refund kab milega?")
        self.assertEqual(intent, "refund_dispute")

    def test_clarification_is_learned(self):
        bank, agent = fresh(SwarV2)
        text = "mujhe kuch karna hai"                       # vague: low confidence
        t = agent.handle(Utterance(text), scripted("balance batao"))
        self.assertTrue(any("clarified" in line for line in t.trace))
        before = agent.nlu.class_counts["balance"]
        self.assertGreaterEqual(before, 11)                # example was added to training data


class TestRobustness(unittest.TestCase):
    """Inputs outside the case log must never crash the agent or move money wrongly."""

    def test_missing_amount_is_asked(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("transfer money to sunita"), scripted("700", "yes"))
        self.assertEqual(bank.ledger, [("TRANSFER", "P3", 700.0)])

    def test_unknown_payee_sends_nothing(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("send 500 to xyz"), scripted("yes"))
        self.assertEqual(bank.ledger, [])
        self.assertIn("could not find", t.spoken)

    def test_empty_payee_reply_sends_nothing(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("transfer money"), scripted(""))
        self.assertEqual(bank.ledger, [])
        self.assertIn("did not catch the payee", t.spoken)

    def test_zero_transfer_sends_nothing(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("send 0 to Sunita"), scripted("yes"))
        self.assertEqual(bank.ledger, [])
        self.assertIn("greater than zero", t.spoken)

    def test_insufficient_balance(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("transfer 999999 to ramesh"), scripted("Ramesh Kumar", "yes"))
        self.assertEqual(bank.ledger, [])
        self.assertIn("not enough", t.spoken)

    def test_invalid_date_asks_again(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("remind me to pay rent on 45th"), scripted("10th"))
        self.assertEqual(bank.reminders[0]["due"].day, 10)

    def test_tomorrow_reminder_keeps_customer_wording(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("remind me tomorrow to pay gas bill"), scripted())
        r = bank.reminders[0]
        self.assertEqual(r["due"], bank.today + timedelta(days=1))
        self.assertIn("gas", r["text"])

    def test_negative_reply_is_not_yes(self):
        bank, agent = fresh(SwarV2)
        agent.handle(Utterance("Send 2000 to Sunita"), scripted("haan nahi, cancel"))
        self.assertEqual(bank.ledger, [])

    def test_v1_never_crashes(self):
        bank, agent = fresh(SwarV1)
        t = agent.handle(Utterance("send money"), scripted())
        self.assertEqual(t.intent, "error")


class TestFreshness(unittest.TestCase):
    def test_rate_comes_from_live_source_with_date(self):
        bank, agent = fresh(SwarV2)
        t = agent.handle(Utterance("Senior citizen FD rate kya hai?"), scripted())
        self.assertIn("7.75%", t.spoken)
        self.assertIn("effective", t.spoken)


if __name__ == "__main__":
    unittest.main()
