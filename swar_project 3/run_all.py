"""Run every check in the project and save the results in sample_output/.

    python run_all.py
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sample_output"

STEPS = [
    ("1. Unit tests", [sys.executable, "-m", "unittest", "-v"], "unit_tests.txt"),
    ("2. Case-log replay (U1-U8)", [sys.executable, "run_log.py", "-v"], "log_replay.txt"),
    ("3. Intent accuracy", [sys.executable, "evaluate_nlu.py"], "nlu_evaluation.txt"),
    ("4. Stress test", [sys.executable, "tests/stress_test.py"], "stress_test.txt"),
]


def main():
    OUT.mkdir(exist_ok=True)
    failed = []
    for title, cmd, fname in STEPS:
        r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8")
        text = r.stdout + r.stderr
        (OUT / fname).write_text(text, encoding="utf-8")
        status = "OK" if r.returncode == 0 else "FAILED"
        if r.returncode:
            failed.append(title)
        tail = [l for l in text.strip().splitlines() if l.strip()][-2:]
        print(f"{title:<32} {status:<7} -> sample_output/{fname}")
        for line in tail:
            print(f"    {line}")
    print("\nAll checks passed." if not failed else f"\nFailed: {', '.join(failed)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
