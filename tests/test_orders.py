import tempfile
import unittest
from pathlib import Path

from app.cart import Cart
from app.catalog import Catalog, Product
from app.orders import OrderStore


def make_cart() -> Cart:
    catalog = Catalog(
        [
            Product("notebook", "دفتر یادداشت", 120000),
            Product("pen", "خودکار", 45000),
        ]
    )
    cart = Cart(catalog)
    cart.add("notebook", 2)
    cart.add("pen", 1)
    return cart


class OrderStoreTests(unittest.TestCase):
    def test_create_and_read_back_order(self):
        with OrderStore(":memory:") as store:
            order = store.create_order(user_id=42, lines=make_cart().lines())
            self.assertEqual(order.total, 2 * 120000 + 45000)
            self.assertEqual(len(order.items), 2)

            loaded = store.get_order(order.id)
            self.assertIsNotNone(loaded)
            self.assertEqual(loaded.user_id, 42)
            self.assertEqual(loaded.total, order.total)
            self.assertEqual(loaded.items[0].name, "دفتر یادداشت")
            self.assertEqual(loaded.items[0].quantity, 2)

    def test_empty_order_is_rejected(self):
        with OrderStore(":memory:") as store:
            with self.assertRaises(ValueError):
                store.create_order(user_id=42, lines=[])

    def test_list_orders_filters_by_user(self):
        with OrderStore(":memory:") as store:
            store.create_order(user_id=1, lines=make_cart().lines())
            store.create_order(user_id=2, lines=make_cart().lines())
            store.create_order(user_id=1, lines=make_cart().lines())
            self.assertEqual(len(store.list_orders()), 3)
            self.assertEqual(len(store.list_orders(user_id=1)), 2)
            self.assertEqual(len(store.list_orders(user_id=99)), 0)

    def test_orders_persist_in_a_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "nested" / "orders.db"
            with OrderStore(db_path) as store:
                order = store.create_order(user_id=7, lines=make_cart().lines())
            with OrderStore(db_path) as reopened:
                loaded = reopened.get_order(order.id)
                self.assertIsNotNone(loaded)
                self.assertEqual(loaded.total, order.total)

    def test_missing_order_returns_none(self):
        with OrderStore(":memory:") as store:
            self.assertIsNone(store.get_order(12345))


if __name__ == "__main__":
    unittest.main()
