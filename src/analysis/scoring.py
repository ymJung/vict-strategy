"""
Functions for computing lead-stock scores from Kiwoom TR responses.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, Iterable, List, Mapping, Sequence
import pandas as pd


NEGATIVE_ARROW = "▼"
POSITIVE_ARROWS = {"▲", "↑"}


@dataclass
class StockScore:
    code: str
    name: str
    score: float
    contributions: Dict[str, float]


def _prepare_0186(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"code", "name", "rank", "rank_change", "change_rate"}
    missing = required - set(frame.columns)
    if missing:
        raise KeyError(f"0186 frame missing columns: {missing}")

    clean = frame.copy()
    clean = clean[clean["change_rate"] >= 0]
    clean["rank"] = clean["rank"].astype(float)
    clean["rank_change"] = clean["rank_change"].astype(float)
    clean["change_rate"] = clean["change_rate"].astype(float)
    return clean


def _prepare_0198(frame: pd.DataFrame) -> pd.DataFrame:
    required = {"code", "name", "rank", "trend_flag", "direction_flag"}
    missing = required - set(frame.columns)
    if missing:
        raise KeyError(f"0198 frame missing columns: {missing}")

    clean = frame.copy()
    clean = clean[clean["direction_flag"] != NEGATIVE_ARROW]
    clean["rank"] = clean["rank"].astype(float)
    return clean


def score_leading_stocks(
    frame_0186: pd.DataFrame,
    frame_0198: pd.DataFrame,
    weights: Mapping[str, float],
    top_n: int = 10,
) -> List[StockScore]:
    """
    Combine TR 0186/0198 frames into a single ranked list of lead stocks.

    Parameters
    ----------
    frame_0186: pandas.DataFrame
        Must expose columns: code, name, rank, rank_change, change_rate
    frame_0198: pandas.DataFrame
        Must expose columns: code, name, rank, trend_flag, direction_flag
    weights: Mapping[str, float]
        Keys:
            - rank_0186
            - rank_change_0186
            - change_rate_0186
            - rank_0198
            - trend_0198
            - direction_0198
    top_n: int
        Number of results to return (default 10).
    """
    prepared_0186 = _prepare_0186(frame_0186)
    prepared_0198 = _prepare_0198(frame_0198)

    # Calculate per-source contributions.
    max_rank_0186 = prepared_0186["rank"].max() or 0
    max_rank_0198 = prepared_0198["rank"].max() or 0

    names: Dict[str, str] = {}
    scores_0186: Dict[str, Dict[str, float]] = {}
    for _, row in prepared_0186.iterrows():
        rank_component = (max_rank_0186 + 1 - row["rank"]) * weights.get(
            "rank_0186", 1.0
        )
        rank_change_component = (-row["rank_change"]) * weights.get(
            "rank_change_0186", 1.0
        )
        change_rate_component = row["change_rate"] * weights.get(
            "change_rate_0186", 1.0
        )
        scores_0186[row["code"]] = {
            "rank_0186": rank_component,
            "rank_change_0186": rank_change_component,
            "change_rate_0186": change_rate_component,
        }
        names[row["code"]] = row["name"]

    scores_0198: Dict[str, Dict[str, float]] = {}
    for _, row in prepared_0198.iterrows():
        rank_component = (max_rank_0198 + 1 - row["rank"]) * weights.get(
            "rank_0198", 1.0
        )
        # Treat ▲/↑ as positive momentum, anything else as neutral.
        trend_component = (
            weights.get("trend_0198", 1.0) if row["trend_flag"] in POSITIVE_ARROWS else 0
        )
        direction_component = (
            weights.get("direction_0198", 1.0)
            if row["direction_flag"] in POSITIVE_ARROWS
            else 0
        )
        scores_0198[row["code"]] = {
            "rank_0198": rank_component,
            "trend_0198": trend_component,
            "direction_0198": direction_component,
        }
        names[row["code"]] = row["name"]

    combined: Dict[str, Dict[str, float]] = {}

    for code, parts in scores_0186.items():
        contribution = combined.setdefault(code, {})
        contribution.update(parts)

    for code, parts in scores_0198.items():
        contribution = combined.setdefault(code, {})
        contribution.update(parts)

    stock_scores: List[StockScore] = []
    for code, contributions in combined.items():
        total = sum(contributions.values())
        stock_scores.append(
            StockScore(
                code=code,
                name=names.get(code, ""),
                score=float(total),
                contributions=contributions,
            )
        )

    stock_scores.sort(key=lambda s: s.score, reverse=True)
    return stock_scores[:top_n]


__all__ = ["StockScore", "score_leading_stocks"]
