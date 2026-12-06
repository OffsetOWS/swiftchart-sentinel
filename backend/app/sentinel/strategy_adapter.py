"""Spot-only strategy adapter boundary for SwiftChart Sentinel.

Sentinel keeps Solana discovery, CoinGecko data handling, conservative
qualification, risk checks, and persistence completely decoupled from
SwiftChart's proprietary technical strategy engine.

In production on https://swiftchart.xyz, qualified assets with complete
1H / 4H / 1D CoinGecko OHLCV history are evaluated through this boundary by
SwiftChart's private strategy engine and filtered strictly to Long + READY +
TRADE outputs (spot only, no short selling).

In this public hackathon repository, the proprietary scoring/strategy rules
remain private and are represented by `ReferenceNoTradeAdapter` by default.
Judges and developers can plug in any custom `SpotStrategyAdapter`
implementation via `set_strategy_adapter(...)`.
"""
from __future__ import annotations

from typing import Protocol


class SpotStrategyAdapter(Protocol):
    """Pluggable evaluation interface for fully qualified Solana spot assets."""

    def evaluate_spot(self, asset: dict, frames: dict[str, list[dict]]) -> list[dict]:
        """Return per-timeframe analysis records for `1h` and `4h` frames.

        Each returned row should include:
            - timeframe: '1h' or '4h'
            - direction: higher-timeframe bias string (or 'NEUTRAL')
            - market_regime: regime label (or 'UNAVAILABLE')
            - reason: plain-language explanation when no setup is ready
            - opportunities: list of spot-only Long + READY + TRADE dicts
        """
        ...


def filter_spot_long_opportunities(opportunities: list[dict]) -> list[dict]:
    """Enforce Sentinel's spot-only Long + TRADE + READY boundary."""
    accepted = []
    for idea in opportunities or []:
        if (
            str(idea.get("direction", "")).lower() == "long"
            and idea.get("strategy_decision") == "TRADE"
            and idea.get("entry_status") == "READY"
        ):
            accepted.append(idea)
    return accepted


class ReferenceNoTradeAdapter:
    """Default public adapter: never fabricates signals when proprietary rules are private."""

    def evaluate_spot(self, asset: dict, frames: dict[str, list[dict]]) -> list[dict]:
        output = []
        for timeframe in ("1h", "4h"):
            bars = frames.get(timeframe) or []
            output.append(
                {
                    "timeframe": timeframe,
                    "direction": "NEUTRAL",
                    "market_regime": "STRATEGY_PRIVATE",
                    "reason": (
                        f"Validated {len(bars)} completed {timeframe.upper()} CoinGecko bars. "
                        "SwiftChart's proprietary strategy engine is kept private in this public "
                        "repository; attach a custom SpotStrategyAdapter to run local signal generation."
                    ),
                    "opportunities": [],
                }
            )
        return output


_adapter: SpotStrategyAdapter = ReferenceNoTradeAdapter()


def get_strategy_adapter() -> SpotStrategyAdapter:
    return _adapter


def set_strategy_adapter(adapter: SpotStrategyAdapter) -> None:
    global _adapter
    _adapter = adapter


def analyze_spot(asset: dict, frames: dict[str, list[dict]]) -> list[dict]:
    """Evaluate a qualified Solana spot asset through the active adapter with strict Long-only filtering."""
    raw_rows = get_strategy_adapter().evaluate_spot(asset, frames)
    sanitized = []
    for row in raw_rows or []:
        sanitized.append({**row, "opportunities": filter_spot_long_opportunities(row.get("opportunities", []))})
    return sanitized
