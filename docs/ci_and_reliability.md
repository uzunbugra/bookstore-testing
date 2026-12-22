# Phase C: CI and reliability

Repository (private): https://github.com/uzunbugra/bookstore-testing

## 1. Workflow inspection

File: `.github/workflows/tests.yml`

| Aspect | Setting |
|---|---|
| Trigger | Every push and every pull request |
| Runner | `ubuntu-latest`, a fresh virtual machine for each run |
| Python version | 3.12, installed by `actions/setup-python@v5` |
| Installation | `python -m pip install -r requirements.txt` |
| Tests | `python -m pytest -v`; a failing test gives a non-zero exit code, which fails the job |
| Coverage | Statement and branch coverage, as a terminal table and `coverage.xml` |
| Artifact upload | `coverage.xml` as artifact `coverage`; `if: always()` runs the step even after failing tests |

## 2. CI runs

| Run | Commit | Result | Tests | Log |
|---|---|---|---|---|
| [1. Correct code](https://github.com/uzunbugra/bookstore-testing/actions/runs/51156350559) | `37a6e07` | Success | 82 passed | `evidence/ci_1_success.log` |
| [2. Temporary fault](https://github.com/uzunbugra/bookstore-testing/actions/runs/51156470885) | `ab3c336` | Failure | 3 failed, 79 passed | `evidence/ci_2_fault.log` |
| [3. Restored code](https://github.com/uzunbugra/bookstore-testing/actions/runs/51156572410) | `10a9510` | Success | 82 passed | `evidence/ci_3_restored.log` |

**The fault.** In `pricing.py:16`, `subtotal >= 15000` was changed to `subtotal > 15000`, so an order of exactly 15,000 cents no longer had free shipping (PR-5). The log of run 2 shows three failures:

| Failing test | Actual | Expected |
|---|---|---|
| `test_free_shipping_boundary[15000-False-False-0]` | 1000 | 0 |
| `test_shipping_uses_original_subtotal[premium]` | 13250 | 12750 |
| `test_shipping_uses_original_subtotal[coupon]` | 15250 | 14250 |

All three use the boundary value 15,000. Tests away from the boundary still passed. The fault was removed with `git revert`, and run 3 confirmed the correction.

### Tool failure: artifact storage quota

The first push ([run 51156108210](https://github.com/uzunbugra/bookstore-testing/actions/runs/51156108210)) was red although every test passed. The log (`evidence/ci_0_quota_failure.log`) shows the cause:

    Failed to CreateArtifact: Artifact storage quota has been hit.

The quota belongs to the whole GitHub account, not to this project. `continue-on-error: true` was added to the upload step, so that the job result depends on the tests and not on storage. The install and test steps are unchanged and still fail the job, as run 2 shows. The upload also failed in runs 1 to 3 for the same reason, so these runs have no downloadable artifact. Their coverage tables are in the saved logs.

## 3. Flaky-test investigation

The demonstration is in `flaky_demo/`, outside the final suite. The file names do not start with `test_`, so a normal `python -m pytest` run does not collect them.

**Symptom.** `flaky_demo/order_dependent.py` has two tests that share one module-level `Bookstore`. They pass in one order and fail in the other.

**Cause.** `test_cancel_restores_stock` cancels order `O1` but does not create it. It relies on `test_order_reduces_stock` having run first. In the opposite order it raises `KeyError: 'O1'`. The application is correct; the test has a hidden dependency on shared state.

**Repair.** In `flaky_demo/isolated.py` a pytest fixture gives every test a new `Bookstore`, and the cancel test places its own order.

**Experiment.** `python flaky_demo/run_demo.py` runs each version ten times in a shuffled order. The run number is the random seed, so both versions get the same ten orders and the result can be reproduced.

| Run | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 | Passed |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Cancel test first? | no | no | no | no | yes | no | yes | no | yes | no | |
| Before repair | pass | pass | pass | pass | FAIL | pass | FAIL | pass | FAIL | pass | 7 / 10 |
| After repair | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | 10 / 10 |

Before the repair, the three failures are exactly the three runs in which the cancel test came first. This confirms the cause. Full output: `evidence/flaky_demo.txt`.

The final suite avoids the problem in the same way: `tests/test_orders.py` uses a fixture that creates a new shop for every test.
