"""Verify Sentinel's public spot-only strategy adapter boundary."""
from app.sentinel import strategy_adapter


def test_default_reference_adapter_never_fabricates_opportunities():
    rows = strategy_adapter.analyze_spot(
        {"mint": "So11111111111111111111111111111111111111112", "symbol": "SOL"},
        {"1h": [{"close": 100.0}] * 260, "4h": [{"close": 100.0}] * 260, "1d": [{"close": 100.0}] * 220},
    )
    assert [row["timeframe"] for row in rows] == ["1h", "4h"]
    assert all(row["opportunities"] == [] for row in rows)
    assert all("private" in row["reason"].lower() for row in rows)


def test_adapter_enforces_long_ready_trade_spot_boundary():
    original = strategy_adapter.get_strategy_adapter()

    class MixedAdapter:
        def evaluate_spot(self, asset, frames):
            return [
                {
                    "timeframe": "4h",
                    "direction": "BULLISH",
                    "market_regime": "TRENDING",
                    "reason": "",
                    "opportunities": [
                        {"direction": "SHORT", "strategy_decision": "TRADE", "entry_status": "READY"},
                        {"direction": "LONG", "strategy_decision": "NO_TRADE", "entry_status": "READY"},
                        {"direction": "LONG", "strategy_decision": "TRADE", "entry_status": "WAIT_RETEST"},
                        {"direction": "LONG", "strategy_decision": "TRADE", "entry_status": "READY", "symbol": "SOL"},
                    ],
                }
            ]

    try:
        strategy_adapter.set_strategy_adapter(MixedAdapter())
        rows = strategy_adapter.analyze_spot({"mint": "So11111111111111111111111111111111111111112"}, {})
        assert len(rows) == 1
        assert len(rows[0]["opportunities"]) == 1
        assert rows[0]["opportunities"][0]["direction"] == "LONG"
        assert rows[0]["opportunities"][0]["symbol"] == "SOL"
    finally:
        strategy_adapter.set_strategy_adapter(original)
