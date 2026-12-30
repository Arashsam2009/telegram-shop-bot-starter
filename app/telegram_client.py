"""Minimal Telegram Bot API client built on ``urllib`` (stdlib only).

This is the transport layer: it knows how to talk HTTP to Telegram and
nothing about shops, carts, or orders. The shop logic in ``app/bot.py``
only depends on the small interface defined here, which keeps it easy to
test with a fake client.
"""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any, Optional

logger = logging.getLogger(__name__)

API_BASE = "https://api.telegram.org"


class TelegramError(RuntimeError):
    """Raised when the Telegram Bot API returns an error response."""


class TelegramClient:
    def __init__(self, bot_token: str, timeout: int = 35) -> None:
        if not bot_token:
            raise ValueError("bot_token must not be empty")
        self._base_url = f"{API_BASE}/bot{bot_token}"
        self._timeout = timeout

    def _call(self, method: str, payload: dict[str, Any]) -> Any:
        request = urllib.request.Request(
            f"{self._base_url}/{method}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self._timeout) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.URLError as exc:
            raise TelegramError(f"network error calling {method}: {exc}") from exc
        if not body.get("ok"):
            raise TelegramError(
                f"Telegram API error in {method}: {body.get('description', body)}"
            )
        return body.get("result")

    def get_updates(self, offset: Optional[int] = None, timeout: int = 30) -> list[dict]:
        """Long-poll for new updates. ``offset`` confirms processed ones."""
        payload: dict[str, Any] = {"timeout": timeout}
        if offset is not None:
            payload["offset"] = offset
        result = self._call("getUpdates", payload)
        return result if isinstance(result, list) else []

    def send_message(self, chat_id: int | str, text: str) -> Any:
        return self._call("sendMessage", {"chat_id": chat_id, "text": text})


def make_admin_notifier(
    client: Optional[TelegramClient], admin_chat_id: Optional[str]
):
    """Return a ``notify(text)`` function for admin order alerts.

    If an admin chat id and a client are configured, the message is sent
    to that chat. Otherwise the notification is only logged, so the shop
    keeps working before an admin chat is set up. Notification failures
    never break checkout.
    """

    def notify(text: str) -> None:
        if client is None or not admin_chat_id:
            logger.info("admin notification (not configured, log only): %s", text)
            return
        try:
            client.send_message(admin_chat_id, text)
        except Exception:  # checkout must succeed even if the alert fails
            logger.exception("failed to send admin notification")

    return notify
