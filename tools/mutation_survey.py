"""Generate every simple mutant automatically and list those that survive.

Run from the project directory:

    python tools/mutation_survey.py

This complements mutation_experiment.py, whose mutants were chosen by hand.
Each mutant changes one operator, number, Boolean default or if-condition in a
temporary copy; the real source files are never modified.
"""
import ast
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORKERS = 4  # each mutant has its own temporary folder, so runs are independent
RELATIONAL = [ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Eq, ast.NotEq]
ARITHMETIC = [ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod]


def replacements(node):
    """Return the (attribute, new value) changes that apply to one syntax node."""
    if isinstance(node, ast.Compare):
        operator = type(node.ops[0])
        if operator in RELATIONAL:
            return [('ops', [new()]) for new in RELATIONAL if new is not operator]
        return [('ops', [ast.NotIn() if operator is ast.In else ast.In()])]
    if isinstance(node, (ast.BinOp, ast.AugAssign)):
        return [('op', new()) for new in ARITHMETIC if new is not type(node.op)]
    if isinstance(node, ast.BoolOp):
        return [('op', ast.Or() if isinstance(node.op, ast.And) else ast.And())]
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        return [('value', not node.value)]
    if isinstance(node, ast.Constant) and isinstance(node.value, int):
        return [('value', node.value + 1), ('value', node.value - 1)]
    if isinstance(node, ast.If):
        return [('test', ast.UnaryOp(ast.Not(), node.test))]
    return []


def generate(source):
    """Yield (line, original text, mutated text, mutated source)."""
    for index, node in enumerate(ast.walk(ast.parse(source))):
        for attribute, value in replacements(node):
            tree = ast.parse(source)
            target = list(ast.walk(tree))[index]
            original = ast.unparse(target).splitlines()[0]
            setattr(target, attribute, value)
            ast.fix_missing_locations(tree)
            yield node.lineno, original, ast.unparse(target).splitlines()[0], ast.unparse(tree)


def survives(file, mutated_source):
    with tempfile.TemporaryDirectory() as folder:
        for name in ('bookstore', 'tests'):
            shutil.copytree(ROOT / name, Path(folder, name),
                            ignore=shutil.ignore_patterns('__pycache__'))
        Path(folder, file).write_text(mutated_source)
        result = subprocess.run(
            [sys.executable, '-m', 'pytest', '-q', '-x', '--tb=no', '-p', 'no:cacheprovider'],
            cwd=folder, capture_output=True, timeout=60)
    if result.returncode not in (0, 1):
        raise SystemExit(f'pytest could not run a mutant of {file}')
    return result.returncode == 0


def main():
    mutants = [(file, *mutant) for file in ('bookstore/pricing.py', 'bookstore/orders.py')
               for mutant in generate((ROOT / file).read_text())]
    with ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(lambda mutant: survives(mutant[0], mutant[4]), mutants))
    survivors = [f'  {file}:{line}  {original}  ->  {mutated}'
                 for (file, line, original, mutated, _), survived in zip(mutants, results)
                 if survived]
    total = len(mutants)
    report = [f'{total} mutants, {total - len(survivors)} killed, {len(survivors)} survived',
              *survivors]
    (ROOT / 'evidence' / 'mutation_survey.txt').write_text('\n'.join(report) + '\n')
    print('\n'.join(report))


if __name__ == '__main__':
    main()
