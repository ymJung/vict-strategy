"""
Command line entrypoint that orchestrates the full vict-strategy workflow.

This module glues together the environment checks, Kiwoom client, scoring
pipeline, theme mapping, CSV logging, and Telegram notifications.  It remains
agnostic of the concrete Kiwoom implementation so that tests can inject the
`StaticKiwoomClient` while production code wires up the real OpenAPI+ adapter.
"""

from __future__ import annotations

from datetime import datetime
from typing import Iterable, Optional

import pandas as pd

from core.environment import ensure_runtime_environment
from settings import Settings, load_settings
from kiwoom.client import (
    KiwoomClientProtocol,
    TRRequest,
    TRResponse,
    TR_0186,
    TR_0198,
)
from analysis.scoring import StockScore, score_leading_stocks
from analysis.theme_mapper import (
    assign_themes_to_stocks,
    load_theme_mapping,
    normalise_theme_stock_name,
    summarise_themes,
)
from notifier.telegram import TelegramNotifier
from logger.csv_logger import CSVLogger
from realtime.monitor import RealtimeMonitor


def _fetch_tr(
    client: KiwoomClientProtocol,
    code: str,
    rq_name: str,
) -> TRResponse:
    request = TRRequest(code=code, rq_name=rq_name, inputs={})
    return client.send_tr(request)


def _score_leading_stocks(
    client: KiwoomClientProtocol, settings: Settings, logger: CSVLogger
) -> tuple[list[StockScore], list[str]]:
    timestamp = datetime.utcnow()
    response_0186 = _fetch_tr(client, TR_0186, "leading-by-value")
    response_0198 = _fetch_tr(client, TR_0198, "realtime-ranking")

    logger.write("0186", response_0186.data, response_0186.received_at)
    logger.write("0198", response_0198.data, response_0198.received_at)

    top_stocks = score_leading_stocks(
        frame_0186=response_0186.data,
        frame_0198=response_0198.data,
        weights=settings.weights_as_dict(),
    )

    theme_lines: list[str] = []
    if settings.theme_db_path and settings.theme_db_path.exists():
        theme_mapping = load_theme_mapping(settings.theme_db_path)
        stock_score_map = {
            normalise_theme_stock_name(score.name): score.score
            for score in top_stocks
        }
        assignments = assign_themes_to_stocks(stock_score_map, theme_mapping)
        theme_results = summarise_themes(assignments)
        theme_lines = [
            f"{result.theme} ({result.total_score:.1f}) - {result.representative_stock or 'N/A'}"
            for result in theme_results[:10]
        ]
    return top_stocks, theme_lines


def _format_stock_lines(stocks: Iterable[StockScore]) -> list[str]:
    lines: list[str] = []
    for score in stocks:
        lines.append(f"{score.name} ({score.score:.1f})")
    return lines


def run_once(client: KiwoomClientProtocol, settings: Optional[Settings] = None) -> str:
    """
    Execute a single analysis cycle and return the formatted Telegram message.
    """
    ensure_runtime_environment()
    settings = settings or load_settings()
    settings.ensure_directories()
    logger = CSVLogger(settings.log_path)

    top_stocks, theme_lines = _score_leading_stocks(client, settings, logger)

    message_lines = ["[주도주 Top10]"]
    message_lines.extend(_format_stock_lines(top_stocks))

    if theme_lines:
        message_lines.append("")
        message_lines.append("[주도테마 Top10]")
        message_lines.extend(theme_lines)

    message = "\n".join(message_lines)

    notifier = TelegramNotifier(
        token=settings.telegram.token_a, chat_id=settings.telegram.chat_id
    )
    notifier.send_message(message)
    return message


def stream_realtime_events(
    client: KiwoomClientProtocol,
    settings: Optional[Settings] = None,
) -> None:
    """
    Consume realtime ticks and dispatch alerts to Telegram bots B (1분) and C (5분).
    """
    ensure_runtime_environment()
    settings = settings or load_settings()
    monitor = RealtimeMonitor(
        min_trade_amount=settings.alarm_min_trade_amount,
        average_window=settings.alarm_average_window,
        trade_multiplier=settings.alarm_trade_multiplier,
    )
    notifier_1m = TelegramNotifier(
        token=settings.telegram.token_b, chat_id=settings.telegram.chat_id
    )
    notifier_5m = TelegramNotifier(
        token=settings.telegram.token_c, chat_id=settings.telegram.chat_id
    )

    for tick in client.iterate_ticks():
        events = monitor.process_tick(
            code=str(tick["code"]),
            price=float(tick["price"]),
            volume=int(tick.get("volume", 0)),
            trade_value=float(tick.get("accumulated_trade_value", 0)),
            timestamp=tick["timestamp"],
        )
        for event in events:
            text = (
                f"[{event.timeframe}분봉수급] {event.code} "
                f"거래대금 {event.trade_value:,.0f} "
                f"당일최고대비 {event.trade_ratio:.1f}%"
            )
            if event.timeframe == 1:
                notifier_1m.send_message(text)
            else:
                notifier_5m.send_message(text)


__all__ = ["run_once", "stream_realtime_events"]
