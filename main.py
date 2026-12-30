"""Entry point: long-poll Telegram and answer with the shop logic.

Usage:
    cp .env.example .env   # then put your BOT_TOKEN in .env
    python3 main.py

All shop behaviour lives in ``app/bot.py``; this file only moves
messages between Telegram and that logic.
"""

from __future__ import annotations

import logging
import time

from app.bot import ShopBot
from app.catalog import load_catalog
from app.config import load_config
from app.orders import OrderStore
from app.telegram_client import TelegramClient, TelegramError, make_admin_notifier

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)


def main() -> None:
    config = load_config()
    catalog = load_catalog(config.products_path)
    order_store = OrderStore(config.database_path)
    client = TelegramClient(config.bot_token)
    shop = ShopBot(
        catalog=catalog,
        order_store=order_store,
        notify_admin=make_admin_notifier(client, config.admin_chat_id),
    )
    logger.info(
        "shop bot started: %d products, admin notifications %s",
        len(catalog),
        "on" if config.admin_chat_id else "log-only (ADMIN_CHAT_ID not set)",
    )

    offset: int | None = None
    while True:
        try:
            updates = client.get_updates(offset=offset, timeout=30)
        except TelegramError:
            logger.exception("getUpdates failed; retrying in 5 seconds")
            time.sleep(5)
            continue
        for update in updates:
            offset = int(update["update_id"]) + 1
            message = update.get("message") or {}
            text = message.get("text")
            chat = message.get("chat") or {}
            sender = message.get("from") or {}
            if not text or "id" not in chat:
                continue
            user_id = int(sender.get("id", chat["id"]))
            reply = shop.handle_message(user_id, text)
            try:
                client.send_message(chat["id"], reply)
            except TelegramError:
                logger.exception("failed to reply to chat %s", chat["id"])


if __name__ == "__main__":
    main()
