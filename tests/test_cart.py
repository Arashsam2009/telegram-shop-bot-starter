import unittest

from app.cart import Cart, CartError, CartManager
from app.catalog import Catalog, Product


def make_catalog() -> Catalog:
    return Catalog(
        [
            Product("notebook", "دفتر یادداشت", 120000, stock=3),
            Product("pen", "خودکار", 45000),
        ]
    )


class CartTests(unittest.TestCase):
    def setUp(self):
        self.cart = Cart(make_catalog())

    def test_add_and_total(self):
        self.cart.add("notebook", 2)
        self.cart.add("pen")
        self.assertEqual(self.cart.item_count(), 3)
        self.assertEqual(self.cart.total(), 2 * 120000 + 45000)
        self.assertEqual(self.cart.quantity_of("notebook"), 2)

    def test_adding_same_product_accumulates(self):
        self.cart.add("pen")
        line = self.cart.add("pen", 2)
        self.assertEqual(line.quantity, 3)
        self.assertEqual(len(self.cart.lines()), 1)

    def test_unknown_product_raises(self):
        with self.assertRaises(CartError):
            self.cart.add("does-not-exist")

    def test_stock_limit_is_enforced(self):
        self.cart.add("notebook", 3)
        with self.assertRaises(CartError):
            self.cart.add("notebook")

    def test_non_positive_quantity_raises(self):
        with self.assertRaises(CartError):
            self.cart.add("pen", 0)
        with self.assertRaises(CartError):
            self.cart.add("pen", -1)

    def test_remove_partial_and_whole_line(self):
        self.cart.add("pen", 3)
        self.cart.remove("pen", 1)
        self.assertEqual(self.cart.quantity_of("pen"), 2)
        self.cart.remove("pen")
        self.assertTrue(self.cart.is_empty())

    def test_remove_missing_product_raises(self):
        with self.assertRaises(CartError):
            self.cart.remove("pen")

    def test_clear(self):
        self.cart.add("pen", 2)
        self.cart.clear()
        self.assertTrue(self.cart.is_empty())
        self.assertEqual(self.cart.total(), 0)


class CartManagerTests(unittest.TestCase):
    def test_carts_are_isolated_per_user(self):
        manager = CartManager(make_catalog())
        manager.cart_for(111).add("pen", 2)
        self.assertTrue(manager.cart_for(222).is_empty())
        self.assertEqual(manager.cart_for(111).item_count(), 2)
        manager.clear(111)
        self.assertTrue(manager.cart_for(111).is_empty())


if __name__ == "__main__":
    unittest.main()
