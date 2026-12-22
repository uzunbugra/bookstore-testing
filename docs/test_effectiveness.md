# Phase B: Test effectiveness

Environment: Python 3.12, pytest 8.4.2, pytest-cov 7.1.0. The original code is kept at the Git tag `baseline`.

## 1. Defect reports

The expanded suite (82 tests, including the 2 starter tests) was first run on the unmodified code: 78 passed and 4 failed. The failures come from three defects. Full output: `evidence/03_expanded_on_original.txt`.

### DEF-01: Premium customers get 10% instead of 15% at exactly 10,000 cents

- **Requirement:** PR-2, 15% for subtotals of at least 10,000 cents
- **Location:** `pricing.py:4`
- **Reproducing test:** `test_premium_discount_boundary[10000-15]` (BV-2)
- **Expected / actual:** 15 / 10
- **Cause and correction:** the comparison excluded the boundary. `subtotal > 10000` became `subtotal >= 10000`.
- **Commit and evidence:** `885e1d9`, `evidence/05_defect1_before_after.txt`

### DEF-02: The full available stock cannot be ordered

- **Requirement:** OR-2, ordering exactly the available stock is permitted
- **Location:** `orders.py:14`
- **Reproducing tests:** `test_quantity_up_to_available_stock_is_accepted[5-0]` (BV-6), `test_last_unit_can_be_ordered[1]` (BV-7)
- **Expected / actual:** order accepted and stock 0 / `ValueError: insufficient stock`
- **Cause and correction:** the comparison rejected equality. `quantity >= self.stock[sku]` became `quantity > self.stock[sku]`.
- **Commit and evidence:** `cc671fa`, `evidence/05_defect2_before_after.txt`

### DEF-03: A shipped order can be cancelled

- **Requirement:** OR-7, SHIPPED is a terminal state
- **Location:** `orders.py:30`
- **Reproducing test:** `test_invalid_transition_changes_nothing[ST9-cancel-shipped]`
- **Expected / actual:** `ValueError` with nothing changed / no exception, so the status becomes CANCELLED and the shipped stock is added back
- **Cause and correction:** only CANCELLED was rejected. `status == 'CANCELLED'` became `status != 'PLACED'`, the same guard that `ship` uses.
- **Commit and evidence:** `21b95e5`, `evidence/05_defect3_before_after.txt`

No test or requirement was changed to obtain passing results. After the third correction all 82 tests pass (`evidence/06_expanded_on_corrected.txt`).

## 2. Coverage

Statement coverage = covered statements / statements. Branch coverage = covered branch outcomes / branch outcomes. The counts come from the `coverage.xml` files in `evidence/`.

| Run | Statement coverage | Branch coverage | Combined column |
|---|---|---|---|
| Starter suite, original code | 30 / 50 = 60.0% | 11 / 26 = 42.3% | 54% |
| Expanded suite, original code | 50 / 50 = 100% | 26 / 26 = 100% | 100% |
| Starter suite, corrected code | 30 / 50 = 60.0% | 11 / 26 = 42.3% | 54% |
| Expanded suite, corrected code | 50 / 50 = 100% | 26 / 26 = 100% | 100% |

The combined column is neither metric: it is (30 + 11) / (50 + 26) = 53.9%.

### What the starter suite missed

| Missed lines | Untested behaviour | Tests that now cover it |
|---|---|---|
| `pricing.py` 3, 15 | Negative subtotals | `test_negative_subtotal_is_rejected` |
| `pricing.py` 5, 7, 9 | Premium and coupon discounts | `test_discount_decision_table` |
| `pricing.py` 17, 19, 21 | Free, premium and express shipping | `test_shipping_decision_table` |
| `orders.py` 11 | Duplicate order ID | `test_order_id_cannot_be_reused` |
| `orders.py` 13, 15 | Invalid order, insufficient stock | `test_invalid_order_is_rejected_without_side_effects` |
| `orders.py` 23–26 | Shipping an order | `test_ship_placed_order`, `test_invalid_transition_changes_nothing` |
| `orders.py` 29–33 | Cancelling an order | `test_cancel_placed_order_restores_stock`, `test_invalid_transition_changes_nothing` |

The 15 missed branch outcomes are the matching sides of the same `if` statements. No statement or branch gap remains.

### Full coverage did not guarantee fault detection

The four failing tests were removed and the other 78 were run on the original code. All 78 passed with 100% statement and 100% branch coverage while all three defects were still present (`evidence/04_passing_tests_only_on_original.txt`). Coverage shows that a line ran, not that it ran with the value that exposes the fault. The defects were found by boundary values and by the state-transition table.

## 3. Mutation experiment

**Method.** `tools/mutation_experiment.py` applies one change at a time to a fresh temporary copy of the corrected project and runs both suites on it. The real files are never modified, so the baseline is restored automatically. Both suites pass on the unmutated copy (2 of 2 and 82 of 82).

| ID | Location | Operator | Original | Mutated | Starter | Expanded | Killed by (expanded suite) |
|---|---|---|---|---|---|---|---|
| M01 | pricing.py:2 | relational | `subtotal < 0` | `subtotal <= 0` | survived | killed | `test_smallest_valid_subtotals[0]` |
| M02 | pricing.py:4 | relational | `subtotal >= 10000` | `subtotal > 10000` | survived | killed | `test_premium_discount_boundary[10000-15]` |
| M03 | pricing.py:4 | boolean | `premium and subtotal` | `premium or subtotal` | survived | killed | `test_order_passes_flags_to_pricing[premium-4000-400+500]` and 12 more |
| M04 | pricing.py:7 | constant | `return 10` | `return 11` | survived | killed | `test_order_passes_flags_to_pricing[premium-4000-400+500]` and 7 more |
| M05 | pricing.py:8 | boolean | `if coupon` | `if not coupon` | survived | killed | `test_valid_order_is_recorded` and 12 more |
| M06 | pricing.py:8 | boolean | `if coupon` | `if coupon or premium` | equivalent | equivalent | – |
| M07 | pricing.py:14 | relational | `subtotal < 0` | `subtotal <= 0` | survived | killed | `test_smallest_valid_subtotals[0]` |
| M08 | pricing.py:16 | relational | `subtotal >= 15000` | `subtotal > 15000` | survived | killed | `test_free_shipping_boundary[15000-False-False-0]` and 2 more |
| M09 | pricing.py:16 | constant | `15000` | `14999` | survived | killed | `test_free_shipping_boundary[14999-False-False-1000]` and 3 more |
| M10 | pricing.py:22 | constant | `return 1000` | `return 1001` | killed | killed | `test_valid_order_is_recorded` and 14 more |
| M11 | pricing.py:26 | arithmetic | `// 100` | `/ 100` | survived | killed | `test_discount_amount_is_rounded_down[19-False-True-1000-0]` and 5 more |
| M12 | pricing.py:27 | arithmetic | `subtotal - discount` | `subtotal + discount` | survived | killed | `test_order_passes_flags_to_pricing[premium-4000-400+500]` and 15 more |
| M13 | pricing.py:27 | arithmetic | `+ shipping_fee` | `- shipping_fee` | survived | killed | `test_valid_order_is_recorded` and 22 more |
| M14 | orders.py:12 | boolean | `or quantity <= 0` | `and quantity <= 0` | survived | killed | `test_invalid_order_is_rejected_without_side_effects[EP13-unknown-sku]` and 1 more |
| M15 | orders.py:12 | relational | `quantity <= 0` | `quantity < 0` | survived | killed | `test_invalid_order_is_rejected_without_side_effects[BV4-zero-quantity]` |
| M16 | orders.py:12 | relational | `unit_price <= 0` | `unit_price < 0` | survived | killed | `test_invalid_order_is_rejected_without_side_effects[BV5-zero-price]` |
| M17 | orders.py:14 | relational | `quantity > self` | `quantity >= self` | survived | killed | `test_quantity_up_to_available_stock_is_accepted[5-0]` and 1 more |
| M18 | orders.py:16 | arithmetic | `quantity * unit_price` | `quantity + unit_price` | survived | killed | `test_valid_order_is_recorded` and 6 more |
| M19 | orders.py:17 | arithmetic | `-= quantity` | `+= quantity` | killed | killed | `test_valid_order_is_recorded` and 11 more |
| M20 | orders.py:24 | relational | `!= 'PLACED'` | `== 'PLACED'` | survived | killed | `test_order_id_cannot_be_reused[SHIPPED]` and 4 more |
| M21 | orders.py:30 | constant | `'PLACED'` | `'SHIPPED'` | survived | killed | `test_orders_only_affect_their_own_sku` and 5 more |
| M22 | orders.py:32 | arithmetic | `+= order` | `-= order` | survived | killed | `test_orders_only_affect_their_own_sku` and 1 more |
| M23 | orders.py:12 | relational | `quantity <= 0` | `quantity == 0` | equivalent | equivalent | – |
| M24 | orders.py:12 | relational | `unit_price <= 0` | `unit_price == 0` | equivalent | equivalent | – |

The starter suite killed only M10 by `test_standard_shipping` and M19 by `test_order_reduces_stock`. Every killing test for every mutant is listed in `evidence/mutation_log.txt` and `evidence/mutation_results.csv`.

### Mutation score

Score = killed / (killed + non-equivalent survived) × 100

| Suite | Killed | Survived, non-equivalent | Equivalent | Invalid | Timeout | Score |
|---|---|---|---|---|---|---|
| Starter | 2 | 19 | 3 | 0 | 0 | 2 / 21 = 9.5% |
| Expanded | 21 | 0 | 3 | 0 | 0 | 21 / 21 = 100% |

### Survivors

The 19 non-equivalent mutants that survived the starter suite are all killed by the tests added in Phase A. None survived the expanded suite, so no further test was needed for the chosen mutants.

Hand-picked mutants can be biased towards faults the tests already catch. `tools/mutation_survey.py` therefore generates every simple relational, arithmetic, Boolean, constant and condition mutant. Of 130 mutants, 128 were killed and 2 survived (`evidence/mutation_survey.txt`). The two survivors were added to the table as M23 and M24 and analysed.

**Equivalent mutants**

- **M06** (`if coupon` → `if coupon or premium`): this line is reached only for non-premium customers, because every premium customer has already returned. `coupon or False` equals `coupon`.
- **M23** (`quantity <= 0` → `quantity == 0`): a negative quantity is still rejected with `ValueError` before any change. If the price is positive, the subtotal is negative and `order_total` rejects it. If the price is zero or negative, the price check rejects it.
- **M24** (`unit_price <= 0` → `unit_price == 0`): the same argument with quantity and price exchanged.

M23 and M24 change the text of the error message in some cases. The brief specifies only the exception type, so they are equivalent with respect to the requirements, not identical programs. If the message were specified, they would count as survivors.

### Coverage compared with mutation score

Coverage measures which code ran. Mutation score measures whether the tests notice when that code is wrong. The starter suite executes 60% of the statements but detects only 9.5% of the mutants. For example, `test_order_reduces_stock` executes the total calculation but never checks the total, so M12, M13 and M18 survive it. The scores apply to these mutants only and do not prove that the program is free of faults.

## 4. Reproducing the results

    python -m pytest -v
    python -m pytest --cov=bookstore --cov-branch --cov-report=term-missing --cov-report=xml
    python tools/mutation_experiment.py
    python tools/mutation_survey.py

To see the original failures without changing the working copy:

    git worktree add ../original baseline
    cp tests/test_pricing.py tests/test_orders.py ../original/tests/
    cd ../original && python -m pytest -v
