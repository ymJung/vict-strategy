"""
Telegram notifier abstraction.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

try:  # pragma: no cover - optional dependency
    from telegram import Bot
except Exception:  # pragma: no cover
    Bot = None  # type: ignore


@dataclass
class TelegramNotifier:
    token: Optional[str]
    chat_id: Optional[str]

    def send_message(self, text: str) -> None:
        if not self.token or not self.chat_id:
            # Avoid throwing in environments where tokens are not configured yet.
            return
        if Bot is None:
            # Defer the message to stdout when python-telegram-bot is missing.
            print(f"[Telegram fallback] {text}")  # pragma: no cover
            return
        bot = Bot(token=self.token)
        bot.send_message(chat_id=self.chat_id, text=text)


__all__ = ["TelegramNotifier"]
