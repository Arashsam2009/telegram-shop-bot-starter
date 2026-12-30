"""Shop conversation logic: commands in, Persian reply text out.

``ShopBot.handle_message`` is deliberately transport-free: it takes a
user id and a text message and returns the reply text. ``main.py`` wires
it to Telegram long polling, and the tests drive it directly with no
network and no bot token.

Commands:
    /start            خوش‌آمد و راهنما
    /catalog          نمایش محصولات
    /add <code> [n]   افزودن محصول به سبد
    /remove <code>    حذف محصول از سبد
    /cart             نمایش سبد خرید
    /clear            خالی‌کردن سبد خرید
    /checkout         ثبت سفارش
    /help             راهنما
"""

from __future__ import annotations

import logging
from typing import Callable, Optional

from .cart import CartError, CartManager
from .catalog import Catalog, format_toman
from .orders import Order, OrderStore

logger = logging.getLogger(__name__)

HELP_TEXT = (
    "🛍 به فروشگاه ما خوش آمدید!\n\n"
    "دستورهای موجود:\n"
    "/catalog — نمایش محصولات\n"
    "/add <کد محصول> [تعداد] — افزودن به سبد خرید\n"
    "/remove <کد محصول> — حذف از سبد خرید\n"
    "/cart — نمایش سبد خرید\n"
    "/clear — خالی‌کردن سبد خرید\n"
    "/checkout — ثبت سفارش\n"
    "/help — نمایش همین راهنما"
)


class ShopBot:
    def __init__(
        self,
        catalog: Catalog,
        order_store: OrderStore,
        notify_admin: Optional[Callable[[str], None]] = None,
    ) -> None:
        self._catalog = catalog
        self._orders = order_store
        self._carts = CartManager(catalog)
        self._notify_admin = notify_admin or (
            lambda text: logger.info("admin notification (log only): %s", text)
        )

    # -- entry point -----------------------------------------------------

    def handle_message(self, user_id: int, text: str) -> str:
        """Handle one incoming text message and return the reply."""
        text = (text or "").strip()
        if not text:
            return HELP_TEXT
        command, _, rest = text.partition(" ")
        command = command.lower().split("@", 1)[0]  # tolerate /cart@MyBot
        args = rest.split()

        if command in ("/start", "/help"):
            return HELP_TEXT
        if command == "/catalog":
            return self._catalog_text()
        if command == "/add":
            return self._add(user_id, args)
        if command == "/remove":
            return self._remove(user_id, args)
        if command == "/cart":
            return self._cart_text(user_id)
        if command == "/clear":
            self._carts.clear(user_id)
            return "🧹 سبد خرید شما خالی شد."
        if command == "/checkout":
            return self._checkout(user_id)
        return "متوجه نشدم. برای دیدن دستورها /help را بفرستید."

    # -- commands --------------------------------------------------------

    def _catalog_text(self) -> str:
        products = self._catalog.list_products()
        if not products:
            return "در حال حاضر محصولی در فروشگاه نیست."
        lines = ["📦 محصولات فروشگاه:\n"]
        for product in products:
            line = f"• {product.name} — {format_toman(product.price)}"
            if product.description:
                line += f"\n  {product.description}"
            line += f"\n  کد محصول: {product.id}   |   افزودن: /add {product.id}"
            lines.append(line)
        return "\n\n".join(lines)

    def _add(self, user_id: int, args: list[str]) -> str:
        if not args:
            return "کد محصول را هم بنویسید؛ مثال: /add notebook"
        quantity = 1
        if len(args) > 1:
            try:
                quantity = int(args[1])
            except ValueError:
                return "تعداد باید عدد باشد؛ مثال: /add notebook 2"
        try:
            line = self._carts.cart_for(user_id).add(args[0], quantity)
        except CartError as exc:
            return f"⚠️ {exc}"
        return (
            f"✅ «{line.product.name}» به سبد اضافه شد "
            f"(تعداد در سبد: {line.quantity}).\n"
            "برای مشاهده سبد /cart و برای ثبت سفارش /checkout را بفرستید."
        )

    def _remove(self, user_id: int, args: list[str]) -> str:
        if not args:
            return "کد محصول را هم بنویسید؛ مثال: /remove notebook"
        quantity: Optional[int] = None
        if len(args) > 1:
            try:
                quantity = int(args[1])
            except ValueError:
                return "تعداد باید عدد باشد؛ مثال: /remove notebook 1"
        try:
            self._carts.cart_for(user_id).remove(args[0], quantity)
        except CartError as exc:
            return f"⚠️ {exc}"
        return "🗑 از سبد خرید حذف شد.\n" + self._cart_text(user_id)

    def _cart_text(self, user_id: int) -> str:
        cart = self._carts.cart_for(user_id)
        if cart.is_empty():
            return "🛒 سبد خرید شما خالی است.\nبرای دیدن محصولات /catalog را بفرستید."
        lines = ["🛒 سبد خرید شما:\n"]
        for line in cart.lines():
            lines.append(
                f"• {line.product.name} × {line.quantity}"
                f" = {format_toman(line.line_total)}"
            )
        lines.append(f"\nجمع کل: {format_toman(cart.total())}")
        lines.append("برای ثبت سفارش /checkout را بفرستید.")
        return "\n".join(lines)

    def _checkout(self, user_id: int) -> str:
        cart = self._carts.cart_for(user_id)
        if cart.is_empty():
            return "🛒 سبد خرید شما خالی است؛ اول با /catalog محصول انتخاب کنید."
        order = self._orders.create_order(user_id, cart.lines())
        cart.clear()
        self._notify_admin(self._admin_text(order))
        return self._order_summary(order)

    # -- formatting ------------------------------------------------------

    @staticmethod
    def _order_summary(order: Order) -> str:
        lines = [f"🧾 سفارش شما با شمارهٔ {order.id} ثبت شد:\n"]
        for item in order.items:
            lines.append(
                f"• {item.name} × {item.quantity}"
                f" = {format_toman(item.line_total)}"
            )
        lines.append(f"\nجمع کل: {format_toman(order.total)}")
        lines.append("به‌زودی برای هماهنگی پرداخت و ارسال با شما تماس می‌گیریم. 🙏")
        return "\n".join(lines)

    @staticmethod
    def _admin_text(order: Order) -> str:
        lines = [
            f"🔔 سفارش جدید #{order.id}",
            f"کاربر: {order.user_id}",
            f"زمان (UTC): {order.created_at}",
            "",
        ]
        for item in order.items:
            lines.append(
                f"• {item.name} ({item.product_id}) × {item.quantity}"
                f" = {format_toman(item.line_total)}"
            )
        lines.append(f"\nجمع کل: {format_toman(order.total)}")
        return "\n".join(lines)
