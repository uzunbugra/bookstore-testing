"""Pricing tests. IDs such as PR-2, BV-2 and D1 refer to docs/test_design.md."""
import pytest

from bookstore.pricing import discount_rate, order_total, shipping_fee


# PR-1: EP-1, EP-4, BV-1

@pytest.mark.parametrize('subtotal', [-500, -1])
@pytest.mark.parametrize('function', [discount_rate, shipping_fee, order_total])
def test_negative_subtotal_is_rejected(function, subtotal):
    flags = (False, False, False) if function is order_total else (False, False)
    with pytest.raises(ValueError):
        function(subtotal, *flags)


@pytest.mark.parametrize('subtotal', [0, 1])
def test_smallest_valid_subtotals(subtotal):
    assert discount_rate(subtotal, True, False) == 10
    assert shipping_fee(subtotal, False, False) == 1000
    assert order_total(subtotal, False, False, False) == subtotal + 1000


# PR-2, PR-3, PR-4: all eight rules of the complete discount table

@pytest.mark.parametrize('subtotal, premium, coupon, expected', [
    pytest.param(20000, True, True, 15, id='rule1-D1'),
    pytest.param(20000, True, False, 15, id='rule2-D1'),
    pytest.param(5000, True, True, 10, id='rule3-D2'),
    pytest.param(5000, True, False, 10, id='rule4-D2'),
    pytest.param(20000, False, True, 5, id='rule5-D3'),
    pytest.param(20000, False, False, 0, id='rule6-D4'),
    pytest.param(5000, False, True, 5, id='rule7-D3'),
    pytest.param(5000, False, False, 0, id='rule8-D4'),
])
def test_discount_decision_table(subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected


# PR-2: BV-2

@pytest.mark.parametrize('subtotal, expected', [
    (9999, 10), (10000, 15), (10001, 15),
])
def test_premium_discount_boundary(subtotal, expected):
    assert discount_rate(subtotal, True, False) == expected


# PR-5, PR-6: all eight rules of the complete shipping table

@pytest.mark.parametrize('subtotal, premium, express, expected', [
    pytest.param(20000, True, True, 0, id='rule1-S1'),
    pytest.param(20000, True, False, 0, id='rule2-S1'),
    pytest.param(20000, False, True, 0, id='rule3-S1'),
    pytest.param(20000, False, False, 0, id='rule4-S1'),
    pytest.param(5000, True, True, 500, id='rule5-S2'),
    pytest.param(5000, True, False, 500, id='rule6-S2'),
    pytest.param(5000, False, True, 1500, id='rule7-S3'),
    pytest.param(5000, False, False, 1000, id='rule8-S4'),
])
def test_shipping_decision_table(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


# PR-5, PR-6: BV-3

@pytest.mark.parametrize('subtotal, premium, express, expected', [
    (14999, False, False, 1000),
    (14999, True, False, 500),
    (14999, False, True, 1500),
    (15000, False, False, 0),
    (15001, False, False, 0),
])
def test_free_shipping_boundary(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


# PR-4, PR-7: expected totals worked out by hand from the brief

@pytest.mark.parametrize('subtotal, premium, coupon, express, expected', [
    pytest.param(5000, False, False, False, 6000, id='5000-0+1000'),
    pytest.param(5000, False, True, True, 6250, id='5000-250+1500'),
    pytest.param(5000, True, True, True, 5000, id='5000-500+500'),
    pytest.param(12000, True, False, False, 10700, id='12000-1800+500'),
    pytest.param(20000, True, False, False, 17000, id='20000-3000+0'),
])
def test_order_total(subtotal, premium, coupon, express, expected):
    assert order_total(subtotal, premium, coupon, express) == expected


# PR-8: BV-8, BV-9. The discount is recovered as subtotal + shipping - total.

@pytest.mark.parametrize('subtotal, premium, coupon, shipping, discount', [
    (19, False, True, 1000, 0),
    (20, False, True, 1000, 1),
    (39, False, True, 1000, 1),
    (40, False, True, 1000, 2),
    (9, True, False, 500, 0),
    (10, True, False, 500, 1),
    (19, True, False, 500, 1),
    (20, True, False, 500, 2),
    pytest.param(10007, True, False, 500, 1501, id='15pct-1501.05'),
    pytest.param(14999, True, False, 500, 2249, id='15pct-2249.85'),
])
def test_discount_amount_is_rounded_down(subtotal, premium, coupon, shipping, discount):
    total = order_total(subtotal, premium, coupon, False)
    assert subtotal + shipping - total == discount


# PR-9: the discounted amounts are below 15,000 but the original subtotal is not

@pytest.mark.parametrize('premium, coupon, expected', [
    pytest.param(True, False, 12750, id='premium'),
    pytest.param(False, True, 14250, id='coupon'),
])
def test_shipping_uses_original_subtotal(premium, coupon, expected):
    assert order_total(15000, premium, coupon, False) == expected
