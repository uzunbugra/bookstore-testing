"""Run both versions ten times in the same ten random orders.

Run from the project directory:

    python flaky_demo/run_demo.py

The run number seeds the shuffle, so the experiment is reproducible.
"""
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TESTS = ['test_order_reduces_stock', 'test_cancel_restores_stock']
RUNS = 10


def main():
    report = []
    for file in ('order_dependent.py', 'isolated.py'):
        passed = 0
        report.append(f'{file}')
        for run in range(1, RUNS + 1):
            order = random.Random(run).sample(TESTS, len(TESTS))
            result = subprocess.run(
                [sys.executable, '-m', 'pytest', '-q', '--tb=line', '-p', 'no:cacheprovider',
                 *(f'flaky_demo/{file}::{test}' for test in order)],
                cwd=ROOT, capture_output=True, text=True)
            if result.returncode not in (0, 1):
                raise SystemExit(result.stdout + result.stderr)
            passed += result.returncode == 0
            outcome = 'PASS' if result.returncode == 0 else 'FAIL'
            summary = result.stdout.strip().splitlines()[-1]
            report.append(f'  run {run:2}  {outcome}  {" -> ".join(order)}  ({summary})')
        report.append(f'  {passed} of {RUNS} runs passed\n')
    text = '\n'.join(report)
    (ROOT / 'evidence' / 'flaky_demo.txt').write_text(text)
    print(text)


if __name__ == '__main__':
    main()
