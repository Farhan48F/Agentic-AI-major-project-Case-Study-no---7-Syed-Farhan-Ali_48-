"""Replay the case-study log (U1-U8) on Swar v1 and Swar v2 and compare.

    python run_log.py            # summary table
    python run_log.py -v         # also print every dialogue turn
"""
import sys

from swar.agents import SwarV1, SwarV2
from swar.scenarios import SCENARIOS, run_scenario

VERBOSE = "-v" in sys.argv


def main():
    results = {}
    for agent in (SwarV1, SwarV2):
        results[agent] = [run_scenario(agent, sc) for sc in SCENARIOS]

    print(f"\n{'#':<4}{'Customer said':<50}{'v1':<6}{'v2':<6}v2 agent behaviour")
    print("-" * 110)
    for i, sc in enumerate(SCENARIOS):
        r1, r2 = results[SwarV1][i], results[SwarV2][i]
        mark = lambda r: "PASS" if r["ok"] else "FAIL"
        print(f"{sc['id']:<4}{sc['said'][:48]:<50}{mark(r1):<6}{mark(r2):<6}{r2['turns'][0].agent_type}")

    print("-" * 110)
    for agent in (SwarV1, SwarV2):
        n = sum(r["ok"] for r in results[agent])
        print(f"{agent.name:<28} task success = {n}/{len(SCENARIOS)} = {100 * n / len(SCENARIOS):.1f}%")

    if VERBOSE:
        for agent in (SwarV1, SwarV2):
            print(f"\n===== {agent.name} =====")
            for sc, r in zip(SCENARIOS, results[agent]):
                print(f"\n[{sc['id']}] Customer: {sc['said']}")
                for q, a in r["dialogue"]:
                    print(f"   Swar asks : {q}\n   Customer  : {a}")
                for t in r["turns"]:
                    if t.spoken:
                        print(f"   Swar says : {t.spoken}")
                    for line in t.trace:
                        print(f"   (trace)   : {line}")
                print(f"   Bank ledger: {r['ledger'] or 'no change'}  ->  {'PASS' if r['ok'] else 'FAIL'}")


if __name__ == "__main__":
    main()
