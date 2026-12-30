"""Product catalog: pure logic, no Telegram or network code.

The catalog is loaded from a JSON file so a shop owner can edit products
without touching Python code. Expected JSON shape (a list of objects):

    [
      {"id": "notebook", "name": "دفتر یادداشت", "price": 120000,
       "description": "دفتر ۱۰۰ برگ", "stock": 20}
    ]

``price`` is an integer amount in تومان (toman). ``stock`` is optional;
when present it limits how many units a cart may hold.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional


@dataclass(frozen=True)
class Product:
    """A single sellable item."""

    id: str
    name: str
    price: int
    description: str = ""
    stock: Optional[int] = None

    def __post_init__(self) -> None:
        if not self.id or not str(self.id).strip():
            raise ValueError("product id must not be empty")
        if not self.name or not str(self.name).strip():
            raise ValueError(f"product {self.id!r}: name must not be empty")
        if not isinstance(self.price, int) or isinstance(self.price, bool):
            raise ValueError(f"product {self.id!r}: price must be an integer")
        if self.price < 0:
            raise ValueError(f"product {self.id!r}: price must not be negative")
        if self.stock is not None and self.stock < 0:
            raise ValueError(f"product {self.id!r}: stock must not be negative")

    @classmethod
    def from_dict(cls, data: dict) -> "Product":
        if not isinstance(data, dict):
            raise ValueError(f"product entry must be an object, got {type(data).__name__}")
        missing = [key for key in ("id", "name", "price") if key not in data]
        if missing:
            raise ValueError(f"product entry is missing fields: {', '.join(missing)}")
        return cls(
            id=str(data["id"]).strip(),
            name=str(data["name"]).strip(),
            price=data["price"],
            description=str(data.get("description", "")).strip(),
            stock=data.get("stock"),
        )


class Catalog:
    """An immutable, id-indexed collection of products."""

    def __init__(self, products: Iterable[Product]) -> None:
        self._by_id: dict[str, Product] = {}
        for product in products:
            if product.id in self._by_id:
                raise ValueError(f"duplicate product id: {product.id!r}")
            self._by_id[product.id] = product

    def __len__(self) -> int:
        return len(self._by_id)

    def __iter__(self):
        return iter(self._by_id.values())

    def __contains__(self, product_id: object) -> bool:
        return product_id in self._by_id

    def list_products(self) -> list[Product]:
        """All products, in the order they were loaded."""
        return list(self._by_id.values())

    def get(self, product_id: str) -> Optional[Product]:
        return self._by_id.get(str(product_id).strip())

    def require(self, product_id: str) -> Product:
        product = self.get(product_id)
        if product is None:
            raise KeyError(f"unknown product id: {product_id!r}")
        return product


def load_catalog(path: str | Path) -> Catalog:
    """Load and validate a catalog from a JSON file."""
    path = Path(path)
    with path.open(encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, list):
        raise ValueError("catalog JSON must be a list of product objects")
    return Catalog(Product.from_dict(entry) for entry in data)


def format_toman(amount: int) -> str:
    """Format an integer amount as e.g. ``۱۲۰٬۰۰۰ تومان``-style grouping.

    Uses Latin digits with thousands separators so amounts stay easy to
    copy and compare; the currency word is Persian.
    """
    return f"{amount:,} تومان"
