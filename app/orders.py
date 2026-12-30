"""Order storage backed by SQLite (standard library ``sqlite3``).

An order is a snapshot: product names and prices are copied into the
database at checkout time, so later catalog edits never rewrite history.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .cart import CartLine


@dataclass(frozen=True)
class OrderItem:
    product_id: str
    name: str
    unit_price: int
    quantity: int

    @property
    def line_total(self) -> int:
        return self.unit_price * self.quantity


@dataclass(frozen=True)
class Order:
    id: int
    user_id: int
    items: tuple[OrderItem, ...]
    total: int
    created_at: str


_SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id    INTEGER NOT NULL,
    total      INTEGER NOT NULL,
    created_at TEXT    NOT NULL
);
CREATE TABLE IF NOT EXISTS order_items (
    order_id   INTEGER NOT NULL REFERENCES orders(id) ON DELETE CASCADE,
    product_id TEXT    NOT NULL,
    name       TEXT    NOT NULL,
    unit_price INTEGER NOT NULL,
    quantity   INTEGER NOT NULL
);
"""


class OrderStore:
    """Creates and reads orders in a SQLite database file.

    Pass ``":memory:"`` for tests or a file path for real use. Parent
    directories of a file path are created automatically.
    """

    def __init__(self, db_path: str | Path = "data/orders.db") -> None:
        self._db_path = str(db_path)
        if self._db_path != ":memory:":
            Path(self._db_path).expanduser().parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA foreign_keys = ON")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    def close(self) -> None:
        self._conn.close()

    def __enter__(self) -> "OrderStore":
        return self

    def __exit__(self, *exc_info: object) -> None:
        self.close()

    def create_order(self, user_id: int, lines: list[CartLine]) -> Order:
        """Persist a checkout from cart lines and return the saved order."""
        if not lines:
            raise ValueError("cannot create an order from an empty cart")
        items = tuple(
            OrderItem(
                product_id=line.product.id,
                name=line.product.name,
                unit_price=line.product.price,
                quantity=line.quantity,
            )
            for line in lines
        )
        total = sum(item.line_total for item in items)
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._conn:  # one transaction: order + its items
            cursor = self._conn.execute(
                "INSERT INTO orders (user_id, total, created_at) VALUES (?, ?, ?)",
                (user_id, total, created_at),
            )
            order_id = int(cursor.lastrowid)
            self._conn.executemany(
                "INSERT INTO order_items"
                " (order_id, product_id, name, unit_price, quantity)"
                " VALUES (?, ?, ?, ?, ?)",
                [
                    (order_id, i.product_id, i.name, i.unit_price, i.quantity)
                    for i in items
                ],
            )
        return Order(
            id=order_id, user_id=user_id, items=items,
            total=total, created_at=created_at,
        )

    def get_order(self, order_id: int) -> Order | None:
        row = self._conn.execute(
            "SELECT id, user_id, total, created_at FROM orders WHERE id = ?",
            (order_id,),
        ).fetchone()
        if row is None:
            return None
        return self._row_to_order(row)

    def list_orders(self, user_id: int | None = None) -> list[Order]:
        """All orders (newest last), optionally filtered to one user."""
        if user_id is None:
            rows = self._conn.execute(
                "SELECT id, user_id, total, created_at FROM orders ORDER BY id"
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT id, user_id, total, created_at FROM orders"
                " WHERE user_id = ? ORDER BY id",
                (user_id,),
            ).fetchall()
        return [self._row_to_order(row) for row in rows]

    def _row_to_order(self, row: sqlite3.Row) -> Order:
        item_rows = self._conn.execute(
            "SELECT product_id, name, unit_price, quantity FROM order_items"
            " WHERE order_id = ? ORDER BY rowid",
            (row["id"],),
        ).fetchall()
        items = tuple(
            OrderItem(
                product_id=r["product_id"],
                name=r["name"],
                unit_price=r["unit_price"],
                quantity=r["quantity"],
            )
            for r in item_rows
        )
        return Order(
            id=row["id"], user_id=row["user_id"], items=items,
            total=row["total"], created_at=row["created_at"],
        )
