"""Configuration from environment variables (with optional .env file).

Only the standard library is used: a tiny ``KEY=value`` parser reads a
local ``.env`` file if one exists, and real environment variables always
win over file values. Secrets never live in source code.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Config:
    bot_token: str
    admin_chat_id: str | None
    products_path: str
    database_path: str


def _read_dotenv(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def load_config(env_file: str | Path = ".env") -> Config:
    """Build a :class:`Config`, raising a clear error if the token is absent."""
    file_values = _read_dotenv(Path(env_file))

    def setting(name: str, default: str = "") -> str:
        return os.environ.get(name, file_values.get(name, default)).strip()

    bot_token = setting("BOT_TOKEN")
    if not bot_token:
        raise RuntimeError(
            "BOT_TOKEN تنظیم نشده است. فایل .env.example را به .env کپی کنید "
            "و توکن ربات را از BotFather در آن قرار دهید."
        )
    admin_chat_id = setting("ADMIN_CHAT_ID") or None
    return Config(
        bot_token=bot_token,
        admin_chat_id=admin_chat_id,
        products_path=setting("PRODUCTS_PATH", "data/products.json"),
        database_path=setting("DATABASE_PATH", "data/orders.db"),
    )
