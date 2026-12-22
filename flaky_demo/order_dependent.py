"""BEFORE the repair: both tests share one shop, so the result depends on order.

The file name does not start with test_, so the normal test run ignores it.
"""
from bookstore.orders import Bookstore

SHOP = Bookstore({'A': 5})


def test_order_reduces_stock():
    SHOP.place('O1', 'A', 2, 2000)
    assert SHOP.stock['A'] == 3


def test_cancel_restores_stock():
    SHOP.cancel('O1')  # works only if the other test has already created O1
    assert SHOP.stock['A'] == 5
