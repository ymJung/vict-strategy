"""
Kiwoom OpenAPI+ client abstractions.

The real interface relies on Windows COM objects which are not available in the
development sandbox.  To keep the codebase testable and to follow the design in
task.md, this module exposes a protocol-style base class that production code
can extend, alongside simple in-memory implementations used by the analysis and
testing layers.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, Iterable, Iterator, List, Mapping, Optional, Sequence
import pandas as pd


TR_0186 = "opt10086"
TR_0198 = "opt10079"


@dataclass(frozen=True)
class TRRequest:
    """Description of a Kiwoom transaction request."""

    code: str
    rq_name: str
    inputs: Mapping[str, str]


@dataclass
class TRResponse:
    """Structured response for a TR call."""

    data: pd.DataFrame
    received_at: datetime


class KiwoomClientProtocol:
    """
    Minimal protocol used by the rest of the project.

    A production implementation should wrap the Kiwoom COM object and translate
    events into synchronous pandas DataFrames.  Tests rely on `StaticKiwoomClient`
    defined below.
    """

    def send_tr(self, request: TRRequest) -> TRResponse:
        raise NotImplementedError

    def register_realtime_symbols(self, symbols: Sequence[str]) -> None:
        raise NotImplementedError

    def iterate_ticks(self) -> Iterator[Dict[str, object]]:
        """
        Yield realtime ticks.  Each tick should provide at least:
        {
            "code": str,
            "price": float,
            "volume": int,
            "accumulated_trade_value": int,
            "timestamp": datetime,
        }
        """
        raise NotImplementedError


class StaticKiwoomClient(KiwoomClientProtocol):
    """
    Deterministic client used for unit tests and offline experimentation.

    Provide pre-baked TR responses keyed by `(tr_code, rq_name)` tuples along
    with optional tick streams.
    """

    def __init__(
        self,
        responses: Mapping[str, pd.DataFrame],
        ticks: Optional[Iterable[Dict[str, object]]] = None,
    ) -> None:
        self._responses = responses
        self._ticks = list(ticks or [])

    def send_tr(self, request: TRRequest) -> TRResponse:
        key = request.code
        if key not in self._responses:
            raise KeyError(f"No static response registered for {key}")
        frame = self._responses[key].copy()
        return TRResponse(data=frame, received_at=datetime.utcnow())

    def register_realtime_symbols(self, symbols: Sequence[str]) -> None:
        # Static client does not need to track symbols.  The method exists to keep
        # parity with the production shape.
        return None

    def iterate_ticks(self) -> Iterator[Dict[str, object]]:
        yield from self._ticks


__all__ = [
    "KiwoomClientProtocol",
    "StaticKiwoomClient",
    "TRRequest",
    "TRResponse",
    "TR_0186",
    "TR_0198",
]
