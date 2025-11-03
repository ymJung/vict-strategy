"""
Theme mapping utilities translating the custom Excel sheet into ranked results.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Mapping, Optional, Sequence, Set
import re

import pandas as pd

THEME_SUFFIX_PATTERN = re.compile(r"(관련주|등|일부)$")


@dataclass
class ThemeAssignment:
    stock: str
    weight: float


@dataclass
class ThemeResult:
    theme: str
    total_score: float
    representative_stock: Optional[str]


def _normalise_stock_name(name: str) -> str:
    name = name.strip()
    name = re.sub(r"\(.*?\)", "", name)
    name = re.sub(r"[\d%]", "", name)
    name = THEME_SUFFIX_PATTERN.sub("", name)
    return name.strip()


def load_theme_mapping(path: Path) -> Dict[str, Set[str]]:
    """
    Load the Excel sheet described in task.md into {theme: {stock, ...}}.
    """
    workbook = pd.read_excel(path, header=None)
    mapping: Dict[str, Set[str]] = {}
    total_rows = workbook.shape[0]

    for idx in range(0, total_rows, 2):
        if idx + 1 >= total_rows:
            break
        theme_cell = workbook.iloc[idx, 0]
        stocks_cell = workbook.iloc[idx + 1, 0]

        if pd.isna(theme_cell) or pd.isna(stocks_cell):
            continue

        theme = str(theme_cell).strip()
        stocks = [
            _normalise_stock_name(part)
            for part in str(stocks_cell).splitlines()
            if part and str(part).strip()
        ]
        mapping.setdefault(theme, set()).update(stocks)
    return mapping


def assign_themes_to_stocks(
    stock_scores: Mapping[str, float],
    theme_mapping: Mapping[str, Iterable[str]],
    bonus_cap: float = 1.2,
) -> Dict[str, List[ThemeAssignment]]:
    """
    Map stocks to themes and fan out their scores with diminishing bonuses.
    """
    stock_to_themes: Dict[str, List[str]] = {}
    for theme, stocks in theme_mapping.items():
        for stock in stocks:
            stock_to_themes.setdefault(stock, []).append(theme)

    assignments: Dict[str, List[ThemeAssignment]] = {}
    for stock_name, score in stock_scores.items():
        themes = stock_to_themes.get(stock_name, [])
        if not themes:
            continue
        if len(themes) == 1:
            assignments.setdefault(themes[0], []).append(
                ThemeAssignment(stock=stock_name, weight=score)
            )
            continue

        increment = (bonus_cap - 1.0) / max(len(themes) - 1, 1)
        # Highest weight for the most recent/given theme (last entry).
        for idx, theme in enumerate(reversed(themes)):
            multiplier = 1.0 + idx * increment
            assignments.setdefault(theme, []).append(
                ThemeAssignment(stock=stock_name, weight=score * multiplier)
            )
    return assignments


def summarise_themes(
    assignments: Mapping[str, Sequence[ThemeAssignment]],
) -> List[ThemeResult]:
    """
    Merge per-stock assignments into ranked themes.
    """
    results: List[ThemeResult] = []
    for theme, items in assignments.items():
        if not items:
            continue
        total = sum(item.weight for item in items)
        representative = max(items, key=lambda it: it.weight).stock
        results.append(
            ThemeResult(
                theme=theme,
                total_score=total,
                representative_stock=representative,
            )
        )
    results.sort(key=lambda item: item.total_score, reverse=True)
    return results


def normalise_theme_stock_name(name: str) -> str:
    return _normalise_stock_name(name)


__all__ = [
    "ThemeAssignment",
    "ThemeResult",
    "load_theme_mapping",
    "assign_themes_to_stocks",
    "summarise_themes",
    "normalise_theme_stock_name",
]
