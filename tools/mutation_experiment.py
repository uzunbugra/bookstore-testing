"""Controlled mutation experiment.

Run from the project directory:

    python tools/mutation_experiment.py

Each mutant is one change applied to a fresh temporary copy of the project, so
the real source files are never modified. The starter suite and the expanded
suite both run on the unmutated copy first; the experiment stops if either fails.
Results are written to evidence/mutation_results.csv and evidence/mutation_log.txt.
"""
import csv
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TIMEOUT = 30
SUITES = {
    'starter': ['tests/test_starter.py'],
    'expanded': ['tests'],
}
PRICING = 'bookstore/pricing.py'
ORDERS = 'bookstore/orders.py'

# ID, operator, file, line, original text, mutated text
MUTANTS = [
    ('M01', 'relational', PRICING, 2, 'subtotal < 0', 'subtotal <= 0'),
    ('M02', 'relational', PRICING, 4, 'subtotal >= 10000', 'subtotal > 10000'),
    ('M03', 'boolean', PRICING, 4, 'premium and subtotal', 'premium or subtotal'),
    ('M04', 'constant', PRICING, 7, 'return 10', 'return 11'),
    ('M05', 'boolean', PRICING, 8, 'if coupon', 'if not coupon'),
    ('M06', 'boolean', PRICING, 8, 'if coupon', 'if coupon or premium'),
    ('M07', 'relational', PRICING, 14, 'subtotal < 0', 'subtotal <= 0'),
    ('M08', 'relational', PRICING, 16, 'subtotal >= 15000', 'subtotal > 15000'),
    ('M09', 'constant', PRICING, 16, '15000', '14999'),
    ('M10', 'constant', PRICING, 22, 'return 1000', 'return 1001'),
    ('M11', 'arithmetic', PRICING, 26, '// 100', '/ 100'),
    ('M12', 'arithmetic', PRICING, 27, 'subtotal - discount', 'subtotal + discount'),
    ('M13', 'arithmetic', PRICING, 27, '+ shipping_fee', '- shipping_fee'),
    ('M14', 'boolean', ORDERS, 12, 'or quantity <= 0', 'and quantity <= 0'),
    ('M15', 'relational', ORDERS, 12, 'quantity <= 0', 'quantity < 0'),
    ('M16', 'relational', ORDERS, 12, 'unit_price <= 0', 'unit_price < 0'),
    ('M17', 'relational', ORDERS, 14, 'quantity > self', 'quantity >= self'),
    ('M18', 'arithmetic', ORDERS, 16, 'quantity * unit_price', 'quantity + unit_price'),
    ('M19', 'arithmetic', ORDERS, 17, '-= quantity', '+= quantity'),
    ('M20', 'relational', ORDERS, 24, "!= 'PLACED'", "== 'PLACED'"),
    ('M21', 'constant', ORDERS, 30, "'PLACED'", "'SHIPPED'"),
    ('M22', 'arithmetic', ORDERS, 32, "+= order", "-= order"),
    # Added after tools/mutation_survey.py reported them as survivors.
    ('M23', 'relational', ORDERS, 12, 'quantity <= 0', 'quantity == 0'),
    ('M24', 'relational', ORDERS, 12, 'unit_price <= 0', 'unit_price == 0'),
]

# Survivors that were analysed by hand and shown to be equivalent.
EQUIVALENT = {
    'M06': 'Line 8 is reached only when premium is false, because lines 4-7 '
           'return for every premium customer. "coupon or False" equals coupon.',
    'M23': 'A negative quantity still raises ValueError before any change: with a '
           'positive price the negative subtotal is rejected by pricing, otherwise '
           'the price check rejects it. Only the message text differs.',
    'M24': 'Same argument as M23 with quantity and unit price exchanged.',
}


def run_suite(suite, mutant=None):
    """Return (outcome, failing tests, last output line) for one suite."""
    with tempfile.TemporaryDirectory() as folder:
        for name in ('bookstore', 'tests'):
            shutil.copytree(ROOT / name, Path(folder, name),
                            ignore=shutil.ignore_patterns('__pycache__'))
        if mutant:
            _, _, file, line, original, mutated = mutant
            path = Path(folder, file)
            lines = path.read_text().splitlines(keepends=True)
            if lines[line - 1].count(original) != 1:
                raise SystemExit(f'{mutant[0]}: "{original}" not found once at {file}:{line}')
            lines[line - 1] = lines[line - 1].replace(original, mutated)
            path.write_text(''.join(lines))
            try:
                compile(path.read_text(), file, 'exec')
            except SyntaxError as error:
                return 'invalid', [], str(error)
        command = [sys.executable, '-m', 'pytest', '-q', '--tb=no', '-rfE',
                   '-p', 'no:cacheprovider', *SUITES[suite]]
        try:
            result = subprocess.run(command, cwd=folder, capture_output=True, text=True,
                                    timeout=TIMEOUT, env={**os.environ, 'COLUMNS': '300'})
        except subprocess.TimeoutExpired:
            return 'timeout', [], f'no result after {TIMEOUT} s'
    summary = result.stdout.strip().splitlines()[-1]
    if result.returncode == 0:
        return 'survived', [], summary
    if result.returncode == 1:
        failing = re.findall(r'^FAILED (\S+?)(?: - .*)?$', result.stdout, re.M)
        return 'killed', failing, summary
    return 'invalid', [], summary


def main():
    log, rows = [], []
    for suite in SUITES:
        outcome, _, summary = run_suite(suite)
        log.append(f'BASELINE {suite}: {summary}')
        if outcome != 'survived':
            raise SystemExit(f'The {suite} suite must pass on the unmutated code: {summary}')

    for mutant in MUTANTS:
        name, operator, file, line, original, mutated = mutant
        row = {'id': name, 'operator': operator, 'location': f'{file}:{line}',
               'original': original, 'mutated': mutated}
        log.append(f'\n{name} {file}:{line} [{operator}]  {original}  ->  {mutated}')
        for suite in SUITES:
            outcome, failing, summary = run_suite(suite, mutant)
            if outcome == 'survived' and name in EQUIVALENT:
                outcome = 'equivalent'
            row[suite] = outcome
            row[f'{suite}_killed_by'] = '; '.join(failing)
            log.append(f'  {suite}: {outcome} ({summary})')
            log.extend(f'    killed by {test}' for test in failing)
        rows.append(row)

    log.append('')
    for suite in SUITES:
        count = {outcome: sum(row[suite] == outcome for row in rows)
                 for outcome in ('killed', 'survived', 'equivalent', 'invalid', 'timeout')}
        scored = count['killed'] + count['survived']
        details = ', '.join(f'{key} {value}' for key, value in count.items())
        log.append(f'SCORE {suite}: {count["killed"]}/{scored} = '
                   f'{100 * count["killed"] / scored:.1f}% ({details})')

    evidence = ROOT / 'evidence'
    evidence.mkdir(exist_ok=True)
    with open(evidence / 'mutation_results.csv', 'w', newline='') as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    (evidence / 'mutation_log.txt').write_text('\n'.join(log) + '\n')
    print('\n'.join(log))


if __name__ == '__main__':
    main()
