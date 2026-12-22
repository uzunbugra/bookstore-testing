"""AFTER the repair: each test gets its own shop and creates its own data."""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    return Bookstore({'A': 5})


def test_order_reduces_stock(shop):
    shop.place('O1', 'A', 2, 2000)
    assert shop.stock['A'] == 3


def test_cancel_restores_stock(shop):
    shop.place('O1', 'A', 2, 2000)
    shop.cancel('O1')
    assert shop.stock['A'] == 5
