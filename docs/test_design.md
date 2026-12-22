# Phase A: Systematic test design

The project brief, section 4, is the test oracle. The implementation was not used to derive expected values. All money is in integer cents.

## 1. Requirements

| ID | Requirement |
|---|---|
| PR-1 | A negative subtotal raises `ValueError`; zero is valid. |
| PR-2 | Premium discount is 15% for subtotal ≥ 10,000, otherwise 10%. |
| PR-3 | Non-premium discount is 5% with a coupon, otherwise 0%. |
| PR-4 | Premium and coupon discounts do not stack. |
| PR-5 | Shipping is free for subtotal ≥ 15,000. |
| PR-6 | Below 15,000: premium 500, non-premium express 1,500, other 1,000. |
| PR-7 | Total = subtotal − discount + shipping. |
| PR-8 | The discount amount is rounded down to whole cents. |
| PR-9 | Shipping eligibility uses the original subtotal, not the discounted one. |
| OR-1 | An order needs a unique ID, an existing SKU, quantity > 0, unit price > 0 and sufficient stock. |
| OR-2 | Ordering exactly the available stock is permitted. |
| OR-3 | An invalid order raises `ValueError` and changes neither inventory nor orders. |
| OR-4 | A successful order decreases stock, stores its total and enters `PLACED`. |
| OR-5 | Shipping a `PLACED` order sets `SHIPPED` and leaves stock unchanged. |
| OR-6 | Cancelling a `PLACED` order sets `CANCELLED` and restores its stock exactly once. |
| OR-7 | `SHIPPED` and `CANCELLED` are terminal. An invalid transition raises `ValueError` and changes neither state nor inventory. |
| OR-8 | Shipping or cancelling an unknown order ID raises `KeyError`. |

## 2. Equivalence partitions

| ID | Input | Partition | Valid? | Representative | Expected |
|---|---|---|---|---|---|
| EP-1 | Discount subtotal | < 0 | No | −500 | `ValueError` |
| EP-2 | Discount subtotal | 0 to 9,999 | Yes | 5,000 | Premium 10% |
| EP-3 | Discount subtotal | ≥ 10,000 | Yes | 20,000 | Premium 15% |
| EP-4 | Shipping subtotal | < 0 | No | −500 | `ValueError` |
| EP-5 | Shipping subtotal | 0 to 14,999 | Yes | 5,000 | Fee depends on flags |
| EP-6 | Shipping subtotal | ≥ 15,000 | Yes | 20,000 | 0 |
| EP-7 | Quantity | ≤ 0 | No | −3 | `ValueError` |
| EP-8 | Quantity | 1 to stock | Yes | 2 of 5 | Accepted |
| EP-9 | Quantity | > stock | No | 9 of 5 | `ValueError` |
| EP-10 | Unit price | ≤ 0 | No | −100 | `ValueError` |
| EP-11 | Unit price | > 0 | Yes | 2,000 | Accepted |
| EP-12 | SKU | In inventory | Yes | `A` | Accepted |
| EP-13 | SKU | Not in inventory | No | `missing` | `ValueError` |
| EP-14 | Order ID | Not used before | Yes | `O1` | Accepted |
| EP-15 | Order ID | Already used, in any status | No | `O1` again | `ValueError` |
| EP-16 | Stock | 0 | Yes as stock | 0 | Every order rejected |
| EP-17 | Stock | > 0 | Yes | 5 | Orders up to 5 accepted |

## 3. Boundary value analysis

Each boundary is tested just below, on and just above.

| ID | Boundary | Values | Expected |
|---|---|---|---|
| BV-1 | Subtotal validity at 0 | −1 / 0 / 1 | Error / valid / valid |
| BV-2 | Premium discount at 10,000 | 9,999 / 10,000 / 10,001 | 10% / 15% / 15% |
| BV-3 | Free shipping at 15,000 | 14,999 / 15,000 / 15,001 | Fee / 0 / 0 |
| BV-4 | Quantity lower limit | 0 / 1 / 2 | Error / accepted / accepted |
| BV-5 | Unit price lower limit | 0 / 1 / 2 | Error / accepted / accepted |
| BV-6 | Quantity upper limit, stock = 5 | 4 / 5 / 6 | Accepted / accepted, stock 0 / error |
| BV-7 | Available stock, quantity = 1 | 0 / 1 / 2 | Error / accepted / accepted |
| BV-8 | Rounding, coupon 5% | 19 / 20 / 39 / 40 | Discount 0 / 1 / 1 / 2 |
| BV-9 | Rounding, premium 10% | 9 / 10 / 19 / 20 | Discount 0 / 1 / 1 / 2 |

## 4. Decision tables

Y = true, N = false, – = don't care. Negative subtotals are handled separately by BV-1.

### 4.1 Discount, complete (2³ = 8 rules)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Premium | Y | Y | Y | Y | N | N | N | N |
| Subtotal ≥ 10,000 | Y | Y | N | N | Y | Y | N | N |
| Coupon | Y | N | Y | N | Y | N | Y | N |
| **Discount** | 15% | 15% | 10% | 10% | 5% | 0% | 5% | 0% |

### 4.2 Discount, reduced (4 rules)

| | D1 | D2 | D3 | D4 |
|---|---|---|---|---|
| Premium | Y | Y | N | N |
| Subtotal ≥ 10,000 | Y | N | – | – |
| Coupon | – | – | Y | N |
| **Discount** | 15% | 10% | 5% | 0% |
| Combines | 1, 2 | 3, 4 | 5, 7 | 6, 8 |

- **D1 and D2:** coupon is irrelevant, because the discounts do not stack and premium takes precedence (PR-4).
- **D3 and D4:** the threshold is irrelevant, because it applies only to premium customers (PR-2, PR-3).
- The combined rules cover 2 + 2 + 2 + 2 = 8 rules, so none is lost or duplicated.

### 4.3 Shipping, complete (2³ = 8 rules)

| | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
|---|---|---|---|---|---|---|---|---|
| Subtotal ≥ 15,000 | Y | Y | Y | Y | N | N | N | N |
| Premium | Y | Y | N | N | Y | Y | N | N |
| Express | Y | N | Y | N | Y | N | Y | N |
| **Fee** | 0 | 0 | 0 | 0 | 500 | 500 | 1,500 | 1,000 |

### 4.4 Shipping, reduced (4 rules)

| | S1 | S2 | S3 | S4 |
|---|---|---|---|---|
| Subtotal ≥ 15,000 | Y | N | N | N |
| Premium | – | Y | N | N |
| Express | – | – | Y | N |
| **Fee** | 0 | 500 | 1,500 | 1,000 |
| Combines | 1, 2, 3, 4 | 5, 6 | 7 | 8 |

- **S1:** both flags are irrelevant, because shipping is free for everyone at the threshold (PR-5).
- **S2:** express is irrelevant, because the 1,500 fee applies only to non-premium customers (PR-6).
- The combined rules cover 4 + 2 + 1 + 1 = 8 rules.

The tests run all eight rules of each complete table. A reduced table assumes that the don't-care inputs really have no effect, and running every rule checks that assumption.

## 5. State-transition table

| ID | Current state | Event | Next state | Stock | Result |
|---|---|---|---|---|---|
| ST-1 | (none) | place, valid | PLACED | − quantity | Returns total |
| ST-2 | (none) | place, invalid | (none) | Unchanged | `ValueError` |
| ST-3 | (none) | ship | (none) | Unchanged | `KeyError` |
| ST-4 | (none) | cancel | (none) | Unchanged | `KeyError` |
| ST-5 | PLACED | ship | SHIPPED | Unchanged | OK |
| ST-6 | PLACED | cancel | CANCELLED | + quantity | OK |
| ST-7 | PLACED | place, same ID | PLACED | Unchanged | `ValueError` |
| ST-8 | SHIPPED | ship | SHIPPED | Unchanged | `ValueError` |
| ST-9 | SHIPPED | cancel | SHIPPED | Unchanged | `ValueError` |
| ST-10 | SHIPPED | place, same ID | SHIPPED | Unchanged | `ValueError` |
| ST-11 | CANCELLED | ship | CANCELLED | Unchanged | `ValueError` |
| ST-12 | CANCELLED | cancel | CANCELLED | Unchanged | `ValueError` |
| ST-13 | CANCELLED | place, same ID | CANCELLED | Unchanged | `ValueError` |

**Interpretation:** the brief requires a unique order ID and does not say that an ID becomes free again after cancellation. ST-10 and ST-13 therefore expect reuse to be rejected.

## 6. Traceability

| Requirement | Design items | Tests |
|---|---|---|
| PR-1 | EP-1, EP-4, BV-1 | `test_negative_subtotal_is_rejected`, `test_smallest_valid_subtotals` |
| PR-2 | EP-2, EP-3, BV-2, D1, D2 | `test_discount_decision_table`, `test_premium_discount_boundary` |
| PR-3 | D3, D4 | `test_discount_decision_table` |
| PR-4 | D1, D2 | `test_discount_decision_table`, `test_order_total` |
| PR-5 | EP-6, BV-3, S1 | `test_shipping_decision_table`, `test_free_shipping_boundary` |
| PR-6 | EP-5, S2, S3, S4 | `test_shipping_decision_table`, `test_free_shipping_boundary` |
| PR-7 | – | `test_order_total` |
| PR-8 | BV-8, BV-9 | `test_discount_amount_is_rounded_down` |
| PR-9 | BV-3 | `test_shipping_uses_original_subtotal` |
| OR-1 | EP-7 to EP-17, BV-4, BV-5, BV-7 | `test_invalid_order_is_rejected_without_side_effects`, `test_smallest_valid_quantity_and_price`, `test_order_id_cannot_be_reused` |
| OR-2 | BV-6, BV-7 | `test_quantity_up_to_available_stock_is_accepted`, `test_last_unit_can_be_ordered` |
| OR-3 | ST-2, ST-7, ST-10, ST-13 | `test_invalid_order_is_rejected_without_side_effects`, `test_order_id_cannot_be_reused` |
| OR-4 | ST-1 | `test_valid_order_is_recorded`, `test_order_passes_flags_to_pricing`, `test_orders_only_affect_their_own_sku` |
| OR-5 | ST-5 | `test_ship_placed_order` |
| OR-6 | ST-6, ST-12 | `test_cancel_placed_order_restores_stock`, `test_invalid_transition_changes_nothing` |
| OR-7 | ST-8, ST-9, ST-11, ST-12 | `test_invalid_transition_changes_nothing` |
| OR-8 | ST-3, ST-4 | `test_unknown_order_raises_key_error` |
