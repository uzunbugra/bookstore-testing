"""Order tests. IDs such as OR-2, BV-6 and ST-9 refer to docs/test_design.md."""
from copy import deepcopy

import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    """A fresh shop for every test, so no test depends on another."""
    return Bookstore({'A': 5, 'B': 3, 'EMPTY': 0})


def snapshot(shop):
    return deepcopy((shop.stock, shop.orders))


def put_order_in_state(shop, state):
    """Create order O1 (2 x A) and move it to the given state."""
    shop.place('O1', 'A', 2, 2000)
    if state == 'SHIPPED':
        shop.ship('O1')
    elif state == 'CANCELLED':
        shop.cancel('O1')
    assert shop.orders['O1']['status'] == state


# OR-4: ST-1

def test_valid_order_is_recorded(shop):
    total = shop.place('O1', 'A', 2, 2000)
    assert total == 5000  # 4000 + 1000 standard shipping
    assert shop.stock == {'A': 3, 'B': 3, 'EMPTY': 0}
    assert shop.orders == {
        'O1': {'sku': 'A', 'quantity': 2, 'total': 5000, 'status': 'PLACED'},
    }


@pytest.mark.parametrize('flags, expected', [
    pytest.param({'premium': True}, 4100, id='premium-4000-400+500'),
    pytest.param({'coupon': True}, 4800, id='coupon-4000-200+1000'),
    pytest.param({'express': True}, 5500, id='express-4000-0+1500'),
])
def test_order_passes_flags_to_pricing(shop, flags, expected):
    assert shop.place('O1', 'A', 2, 2000, **flags) == expected
    assert shop.orders['O1']['total'] == expected


def test_orders_only_affect_their_own_sku(shop):
    shop.place('O1', 'A', 2, 2000)
    shop.place('O2', 'B', 1, 2000)
    shop.cancel('O1')
    assert shop.stock == {'A': 5, 'B': 2, 'EMPTY': 0}
    assert shop.orders['O2']['status'] == 'PLACED'


# OR-1, OR-3: ST-2

@pytest.mark.parametrize('sku, quantity, unit_price', [
    pytest.param('missing', 1, 2000, id='EP13-unknown-sku'),
    pytest.param('A', -3, 2000, id='EP7-negative-quantity'),
    pytest.param('A', 0, 2000, id='BV4-zero-quantity'),
    pytest.param('A', 1, -100, id='EP10-negative-price'),
    pytest.param('A', 1, 0, id='BV5-zero-price'),
    pytest.param('A', 6, 2000, id='BV6-one-above-stock'),
    pytest.param('A', 9, 2000, id='EP9-far-above-stock'),
    pytest.param('EMPTY', 1, 2000, id='BV7-no-stock'),
])
def test_invalid_order_is_rejected_without_side_effects(shop, sku, quantity, unit_price):
    shop.place('existing', 'B', 1, 2000)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', sku, quantity, unit_price)
    assert snapshot(shop) == before


# OR-1: BV-4, BV-5

@pytest.mark.parametrize('quantity, unit_price, expected_total', [
    (1, 1, 1001), (2, 1, 1002), (1, 2, 1002),
])
def test_smallest_valid_quantity_and_price(shop, quantity, unit_price, expected_total):
    assert shop.place('O1', 'A', quantity, unit_price) == expected_total
    assert shop.stock['A'] == 5 - quantity


# OR-1, OR-3: ST-7, ST-10, ST-13

@pytest.mark.parametrize('state', ['PLACED', 'SHIPPED', 'CANCELLED'])
def test_order_id_cannot_be_reused(shop, state):
    put_order_in_state(shop, state)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        shop.place('O1', 'B', 1, 2000)
    assert snapshot(shop) == before


# OR-2: BV-6, BV-7

@pytest.mark.parametrize('quantity, remaining', [(4, 1), (5, 0)])
def test_quantity_up_to_available_stock_is_accepted(shop, quantity, remaining):
    shop.place('O1', 'A', quantity, 2000)
    assert shop.stock['A'] == remaining
    assert shop.orders['O1']['quantity'] == quantity


@pytest.mark.parametrize('stock', [1, 2])
def test_last_unit_can_be_ordered(stock):
    shop = Bookstore({'A': stock})
    shop.place('O1', 'A', 1, 2000)
    assert shop.stock['A'] == stock - 1


# OR-5: ST-5

def test_ship_placed_order(shop):
    put_order_in_state(shop, 'PLACED')
    shop.ship('O1')
    assert shop.orders['O1']['status'] == 'SHIPPED'
    assert shop.stock['A'] == 3


# OR-6: ST-6

def test_cancel_placed_order_restores_stock(shop):
    put_order_in_state(shop, 'PLACED')
    shop.cancel('O1')
    assert shop.orders['O1']['status'] == 'CANCELLED'
    assert shop.stock['A'] == 5


# OR-6, OR-7: ST-8, ST-9, ST-11, ST-12

@pytest.mark.parametrize('state, event', [
    pytest.param('SHIPPED', 'ship', id='ST8-ship-shipped'),
    pytest.param('SHIPPED', 'cancel', id='ST9-cancel-shipped'),
    pytest.param('CANCELLED', 'ship', id='ST11-ship-cancelled'),
    pytest.param('CANCELLED', 'cancel', id='ST12-cancel-cancelled'),
])
def test_invalid_transition_changes_nothing(shop, state, event):
    put_order_in_state(shop, state)
    before = snapshot(shop)
    with pytest.raises(ValueError):
        getattr(shop, event)('O1')
    assert snapshot(shop) == before


# OR-8: ST-3, ST-4

@pytest.mark.parametrize('event', ['ship', 'cancel'])
def test_unknown_order_raises_key_error(shop, event):
    before = snapshot(shop)
    with pytest.raises(KeyError):
        getattr(shop, event)('unknown')
    assert snapshot(shop) == before
