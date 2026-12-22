# Online Bookstore testing project

A small Python bookstore with a systematic test suite. The project brief defines the requirements; the implementation is not the specification.

## Running the tests

Use Python 3.12 and run the commands from this directory.

    python -m pip install -r requirements.txt
    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml

Expected result: 82 passed.

## Reproducing the experiments

    python tools/mutation_experiment.py
    python tools/mutation_survey.py
    python flaky_demo/run_demo.py

These commands overwrite the matching files in `evidence/`. They never change the application code.

## Contents

| Path | Content |
|---|---|
| `bookstore/` | Corrected application |
| `tests/` | Starter tests and expanded tests |
| `docs/` | Test design, test effectiveness, CI and reliability |
| `tools/` | Mutation experiment scripts |
| `flaky_demo/` | Order-dependent test and its repair, not part of the suite |
| `evidence/` | Test, coverage, mutation and CI outputs |

The original, uncorrected code is available at the Git tag `baseline`.
