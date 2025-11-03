"""
Runtime configuration loader for the vict-strategy project.

The requirements in task.md push every module to source values from a shared
settings layer.  This module centralises that responsibility so other pieces
can remain focused on their domain logic.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Mapping, Optional
import os

try:
    from dotenv import dotenv_values
except ImportError:  # pragma: no cover - optional dependency
    dotenv_values = None  # type: ignore


DEFAULT_ENV_PATH = Path(".env")


def _load_env_file(path: Path) -> Dict[str, str]:
    """
    Load key/value pairs from an .env file.  Falls back to an empty dict when
    python-dotenv is unavailable so the application can continue with defaults.
    """
    if not path.exists():
        return {}
    if dotenv_values is None:
        # Avoid hard failure when python-dotenv is missing while still encouraging
        # contributors to install it for a smoother workflow.
        return {}
    return {k: v for k, v in dotenv_values(str(path)).items() if v is not None}


def _coerce_float(source: Mapping[str, str], key: str, default: float) -> float:
    raw = source.get(key)
    if raw is None:
        return default
    try:
        return float(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid float for {key!r}: {raw!r}") from exc


def _coerce_int(source: Mapping[str, str], key: str, default: int) -> int:
    raw = source.get(key)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {key!r}: {raw!r}") from exc


@dataclass
class TelegramConfig:
    token_a: Optional[str] = None
    token_b: Optional[str] = None
    token_c: Optional[str] = None
    chat_id: Optional[str] = None


@dataclass
class Settings:
    """Container for configuration shared across modules."""

    theme_db_path: Optional[Path] = None
    log_path: Path = Path("logs")

    weight_rank_0186: float = 1.0
    weight_rank_change_0186: float = 1.0
    weight_change_rate_0186: float = 1.0
    weight_rank_0198: float = 1.0
    weight_trend_0198: float = 1.0
    weight_direction_0198: float = 1.0

    alarm_min_trade_amount: int = 500_000_000
    alarm_average_window: int = 5
    alarm_trade_multiplier: float = 3.0

    telegram: TelegramConfig = field(default_factory=TelegramConfig)

    def ensure_directories(self) -> None:
        """Create folders that should always exist at runtime."""
        self.log_path.mkdir(parents=True, exist_ok=True)

    def weights_as_dict(self) -> Dict[str, float]:
        return {
            "rank_0186": self.weight_rank_0186,
            "rank_change_0186": self.weight_rank_change_0186,
            "change_rate_0186": self.weight_change_rate_0186,
            "rank_0198": self.weight_rank_0198,
            "trend_0198": self.weight_trend_0198,
            "direction_0198": self.weight_direction_0198,
        }


def load_settings(env_path: Optional[Path] = None) -> Settings:
    """
    Load project settings from environment variables and the optional .env file.

    Values from os.environ take precedence over the .env file to keep production
    overrides simple.
    """
    path = env_path or DEFAULT_ENV_PATH
    file_values = _load_env_file(path)

    merged: Dict[str, str] = {**file_values, **os.environ}

    theme_db_path = (
        Path(merged["THEME_DB_PATH"]) if "THEME_DB_PATH" in merged else None
    )
    log_path = Path(merged.get("LOG_PATH", "logs"))

    settings = Settings(
        theme_db_path=theme_db_path,
        log_path=log_path,
        weight_rank_0186=_coerce_float(merged, "WEIGHT_RANK_0186", 1.0),
        weight_rank_change_0186=_coerce_float(
            merged, "WEIGHT_RANK_CHANGE_0186", 1.0
        ),
        weight_change_rate_0186=_coerce_float(
            merged, "WEIGHT_CHANGE_RATE_0186", 1.0
        ),
        weight_rank_0198=_coerce_float(merged, "WEIGHT_RANK_0198", 1.0),
        weight_trend_0198=_coerce_float(merged, "WEIGHT_TREND_0198", 1.0),
        weight_direction_0198=_coerce_float(
            merged, "WEIGHT_DIRECTION_0198", 1.0
        ),
        alarm_min_trade_amount=_coerce_int(
            merged, "ALARM_MIN_TRADE_AMOUNT", 500_000_000
        ),
        alarm_average_window=_coerce_int(
            merged, "ALARM_AVERAGE_WINDOW", 5
        ),
        alarm_trade_multiplier=_coerce_float(
            merged, "ALARM_TRADE_MULTIPLIER", 3.0
        ),
    )

    settings.telegram = TelegramConfig(
        token_a=merged.get("TELEGRAM_BOT_TOKEN_A"),
        token_b=merged.get("TELEGRAM_BOT_TOKEN_B"),
        token_c=merged.get("TELEGRAM_BOT_TOKEN_C"),
        chat_id=merged.get("TELEGRAM_CHAT_ID"),
    )

    return settings


__all__ = ["Settings", "TelegramConfig", "load_settings"]
