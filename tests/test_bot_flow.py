"""End-to-end conversation tests: no Telegram token, no network."""

import unittest

from app.bot import ShopBot
from app.catalog import Catalog, Product
from app.orders import OrderStore
from app.telegram_client import make_admin_notifier


def make_shop(notifications=None):
    catalog = Catalog(
        [
            Product("notebook", "دفتر یادداشت", 120000, stock=5),
            Product("pen", "خودکار", 45000),
        ]
    )
    store = OrderStore(":memory:")
    notify = notifications.append if notifications is not None else None
    return ShopBot(catalog, store, notify_admin=notify), store


class ShopBotFlowTests(unittest.TestCase):
    def test_start_and_help_show_commands(self):
        shop, _ = make_shop()
        self.assertIn("/catalog", shop.handle_message(1, "/start"))
        self.assertIn("/checkout", shop.handle_message(1, "/help"))

    def test_catalog_lists_products_and_prices(self):
        shop, _ = make_shop()
        reply = shop.handle_message(1, "/catalog")
        self.assertIn("دفتر یادداشت", reply)
        self.assertIn("120,000 تومان", reply)
        self.assertIn("/add notebook", reply)

    def test_add_cart_and_checkout_flow(self):
        notifications = []
        shop, store = make_shop(notifications)
        shop.handle_message(9, "/add notebook 2")
        shop.handle_message(9, "/add pen")
        cart_reply = shop.handle_message(9, "/cart")
        self.assertIn("285,000 تومان", cart_reply)

        checkout_reply = shop.handle_message(9, "/checkout")
        self.assertIn("سفارش شما", checkout_reply)
        self.assertIn("285,000 تومان", checkout_reply)

        orders = store.list_orders(user_id=9)
        self.assertEqual(len(orders), 1)
        self.assertEqual(orders[0].total, 285000)

        # Cart is emptied after checkout and the admin was notified.
        self.assertIn("خالی", shop.handle_message(9, "/cart"))
        self.assertEqual(len(notifications), 1)
        self.assertIn("سفارش جدید", notifications[0])

    def test_checkout_with_empty_cart_asks_for_products(self):
        shop, store = make_shop()
        reply = shop.handle_message(3, "/checkout")
        self.assertIn("خالی", reply)
        self.assertEqual(store.list_orders(), [])

    def test_remove_and_clear(self):
        shop, _ = make_shop()
        shop.handle_message(5, "/add pen 2")
        shop.handle_message(5, "/remove pen 1")
        self.assertIn("45,000 تومان", shop.handle_message(5, "/cart"))
        shop.handle_message(5, "/clear")
        self.assertIn("خالی", shop.handle_message(5, "/cart"))

    def test_users_do_not_share_carts(self):
        shop, _ = make_shop()
        shop.handle_message(100, "/add pen")
        self.assertIn("خالی", shop.handle_message(200, "/cart"))

    def test_bad_input_gets_a_helpful_reply(self):
        shop, _ = make_shop()
        self.assertIn("/help", shop.handle_message(1, "سلام"))
        self.assertIn("پیدا نشد", shop.handle_message(1, "/add unknown"))
        self.assertIn("عدد", shop.handle_message(1, "/add pen دو"))
        self.assertIn("کد محصول", shop.handle_message(1, "/add"))

    def test_command_with_bot_username_suffix(self):
        shop, _ = make_shop()
        self.assertIn("دفتر یادداشت", shop.handle_message(1, "/catalog@MyShopBot"))


class AdminNotifierTests(unittest.TestCase):
    def test_unconfigured_notifier_is_a_quiet_no_op(self):
        notify = make_admin_notifier(client=None, admin_chat_id=None)
        notify("سفارش جدید")  # must not raise

    def test_configured_notifier_sends_to_admin_chat(self):
        sent = []

        class FakeClient:
            def send_message(self, chat_id, text):
                sent.append((chat_id, text))

        notify = make_admin_notifier(FakeClient(), "12345")
        notify("سفارش جدید #1")
        self.assertEqual(sent, [("12345", "سفارش جدید #1")])

    def test_notifier_failure_does_not_raise(self):
        class BrokenClient:
            def send_message(self, chat_id, text):
                raise RuntimeError("network down")

        notify = make_admin_notifier(BrokenClient(), "12345")
        with self.assertLogs("app.telegram_client", level="ERROR"):
            notify("سفارش جدید")  # must not raise, only log


if __name__ == "__main__":
    unittest.main()
