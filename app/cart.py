"""Per-user shopping cart: pure logic, no Telegram or network code."""

from __future__ import annotations

from dataclasses import dataclass

from .catalog import Catalog, Product


class CartError(ValueError):
    """Raised when a cart operation cannot be completed."""


@dataclass(frozen=True)
class CartLine:
    """One product plus its quantity, with a computed line total."""

    product: Product
    quantity: int

    @property
    def line_total(self) -> int:
        return self.product.price * self.quantity


class Cart:
    """A single user's cart. Quantities are keyed by product id."""

    def __init__(self, catalog: Catalog) -> None:
        self._catalog = catalog
        self._quantities: dict[str, int] = {}

    def add(self, product_id: str, quantity: int = 1) -> CartLine:
        """Add ``quantity`` units of a product and return the updated line."""
        if quantity <= 0:
            raise CartError("تعداد باید بیشتر از صفر باشد.")
        product = self._catalog.get(product_id)
        if product is None:
            raise CartError(f"محصولی با کد «{product_id}» پیدا نشد.")
        new_quantity = self._quantities.get(product.id, 0) + quantity
        if product.stock is not None and new_quantity > product.stock:
            raise CartError(
                f"موجودی «{product.name}» فقط {product.stock} عدد است."
            )
        self._quantities[product.id] = new_quantity
        return CartLine(product=product, quantity=new_quantity)

    def remove(self, product_id: str, quantity: int | None = None) -> None:
        """Remove units of a product.

        With ``quantity=None`` the whole line is removed; otherwise that
        many units are removed and the line disappears at zero.
        """
        product = self._catalog.get(product_id)
        key = product.id if product is not None else str(product_id).strip()
        if key not in self._quantities:
            raise CartError(f"محصول «{product_id}» در سبد خرید شما نیست.")
        if quantity is None:
            del self._quantities[key]
            return
        if quantity <= 0:
            raise CartError("تعداد باید بیشتر از صفر باشد.")
        remaining = self._quantities[key] - quantity
        if remaining <= 0:
            del self._quantities[key]
        else:
            self._quantities[key] = remaining

    def clear(self) -> None:
        self._quantities.clear()

    def is_empty(self) -> bool:
        return not self._quantities

    def lines(self) -> list[CartLine]:
        """Cart lines in the order products were first added."""
        return [
            CartLine(product=self._catalog.require(pid), quantity=qty)
            for pid, qty in self._quantities.items()
        ]

    def quantity_of(self, product_id: str) -> int:
        return self._quantities.get(str(product_id).strip(), 0)

    def item_count(self) -> int:
        return sum(self._quantities.values())

    def total(self) -> int:
        return sum(line.line_total for line in self.lines())


class CartManager:
    """Holds one :class:`Cart` per user id, created on first use."""

    def __init__(self, catalog: Catalog) -> None:
        self._catalog = catalog
        self._carts: dict[int, Cart] = {}

    def cart_for(self, user_id: int) -> Cart:
        cart = self._carts.get(user_id)
        if cart is None:
            cart = Cart(self._catalog)
            self._carts[user_id] = cart
        return cart

    def clear(self, user_id: int) -> None:
        cart = self._carts.get(user_id)
        if cart is not None:
            cart.clear()
