"""
Realtime monitoring utilities for lead-stock liquidity alerts.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, Iterable, List, Optional, Tuple


@dataclass
class Candle:
    start: datetime
    end: datetime
    open: float
    high: float
    low: float
    close: float
    volume: int
    trade_value: float

    def copy(self) -> "Candle":
        return Candle(
            start=self.start,
            end=self.end,
            open=self.open,
            high=self.high,
            low=self.low,
            close=self.close,
            volume=self.volume,
            trade_value=self.trade_value,
        )


@dataclass
class RealtimeEvent:
    timeframe: int
    code: str
    trade_value: float
    trade_ratio: float
    candle: Candle


class CandleSeries:
    """
    Maintains rolling candlestick data for a fixed timeframe.
    """

    def __init__(self, timeframe_minutes: int, average_window: int) -> None:
        self.timeframe = timeframe_minutes
        self.average_window = max(1, average_window)
        self._active: Optional[Candle] = None
        self._history: List[Candle] = []
        self._highest_trade_value: float = 0.0

    def _round_start(self, timestamp: datetime) -> datetime:
        minute = (timestamp.minute // self.timeframe) * self.timeframe
        return timestamp.replace(minute=minute, second=0, microsecond=0)

    def _active_interval(self, timestamp: datetime) -> Tuple[datetime, datetime]:
        start = self._round_start(timestamp)
        end = start + timedelta(minutes=self.timeframe)
        return start, end

    def update(self, price: float, volume: int, trade_value: float, timestamp: datetime) -> Candle:
        start, end = self._active_interval(timestamp)
        if self._active is None or timestamp >= self._active.end:
            if self._active is not None:
                self._history.append(self._active)
                self._highest_trade_value = max(
                    self._highest_trade_value, self._active.trade_value
                )
                if len(self._history) > self.average_window:
                    self._history = self._history[-self.average_window :]
            self._active = Candle(
                start=start,
                end=end,
                open=price,
                high=price,
                low=price,
                close=price,
                volume=volume,
                trade_value=trade_value,
            )
        else:
            candle = self._active
            candle.high = max(candle.high, price)
            candle.low = min(candle.low, price)
            candle.close = price
            candle.volume += volume
            candle.trade_value = trade_value
        return self._active.copy()

    @property
    def average_trade_value(self) -> float:
        if not self._history:
            return 0.0
        return sum(item.trade_value for item in self._history) / len(self._history)

    @property
    def highest_trade_value(self) -> float:
        candidates = [self._highest_trade_value]
        if self._active is not None:
            candidates.append(self._active.trade_value)
        return max(candidates)


class RealtimeMonitor:
    """
    Evaluates realtime ticks and emits events when liquidity spikes occur.
    """

    def __init__(
        self,
        min_trade_amount: float,
        average_window: int,
        trade_multiplier: float,
    ) -> None:
        self.min_trade_amount = min_trade_amount
        self.trade_multiplier = trade_multiplier

        self.series: Dict[str, Dict[int, CandleSeries]] = {}
        self.average_window = average_window

    def _ensure_series(self, code: str, timeframe: int) -> CandleSeries:
        symbol_series = self.series.setdefault(code, {})
        if timeframe not in symbol_series:
            symbol_series[timeframe] = CandleSeries(
                timeframe_minutes=timeframe,
                average_window=self.average_window,
            )
        return symbol_series[timeframe]

    def process_tick(
        self,
        code: str,
        price: float,
        volume: int,
        trade_value: float,
        timestamp: datetime,
    ) -> List[RealtimeEvent]:
        """
        Update candle series and return any events that should be triggered.
        """
        events: List[RealtimeEvent] = []
        for timeframe in (1, 5):
            series = self._ensure_series(code, timeframe)
            candle = series.update(price, volume, trade_value, timestamp)

            if candle.trade_value < self.min_trade_amount:
                continue
            if candle.close <= candle.open:
                continue

            avg_trade = series.average_trade_value
            if avg_trade > 0 and candle.trade_value < avg_trade * self.trade_multiplier:
                continue

            highest = series.highest_trade_value or candle.trade_value
            ratio = candle.trade_value / highest if highest else 1.0
            events.append(
                RealtimeEvent(
                    timeframe=timeframe,
                    code=code,
                    trade_value=candle.trade_value,
                    trade_ratio=ratio * 100,
                    candle=candle,
                )
            )
        return events


__all__ = ["RealtimeMonitor", "RealtimeEvent", "Candle"]
