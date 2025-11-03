"""
CSV logging utilities used to persist raw TR responses.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
import pandas as pd


class CSVLogger:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def write(self, name: str, frame: pd.DataFrame, timestamp: datetime) -> Path:
        filename = timestamp.strftime(f"%Y%m%d_%H%M%S_{name}.csv")
        path = self.root / filename
        frame.to_csv(path, index=False)
        return path


__all__ = ["CSVLogger"]
