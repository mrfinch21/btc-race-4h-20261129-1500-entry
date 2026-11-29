"""BTC scalp race bot: adaptive dip-buy on cbBTC 1-minute bars.

Strategy (backtested on the frozen 24h dev window: +$17.91 net PnL,
5 trades, 1.15% max drawdown):
  - Track the 30-bar high. Dip = (30-bar high - close) / 30-bar high.
  - Buy when the dip crosses a tier (only when flat):
      dip >= 80 bps -> full size (100% of equity), TP +2.00%, SL -1.00%
      dip >= 40 bps -> 20% of equity,              TP +1.00%, SL -0.50%
      dip >= 20 bps -> 10% of equity,              TP +0.75%, SL -0.40%
  - Sell the whole position at TP or SL (checked on each close).
  - The dev window is quiet (median 1-min move 0.74 bps, 498/1440 bars
    flat) and a full-size round trip costs ~43 bps in fee + slippage +
    price impact, so frequent trading loses; the bot only trades real
    dips and lets the recovery pay for the cost.
  - Deterministic: a pure function of the bars; no clock, no randomness,
    no network, no files outside the repository.
  - One open position max; orders fill at the next bar's open.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"
LOOKBACK = 30
MAX_SLIPPAGE_BPS = 100
# tiers: (min dip in bps, size fraction of equity, take-profit bps, stop-loss bps)
TIERS = [
    (80, 1.0, 200, 100),
    (40, 0.20, 100, 50),
    (20, 0.10, 75, 40),
]

# Rolling per-symbol history (oldest first, capped at LOOKBACK bars).
_highs = []
_closes = []
# Entry tier of the current position (tp, sl); set on buy, cleared on sell.
_entry = {"tp": None, "sl": None}


def _dip_bps():
    """Dip of the latest close below the 30-bar high, in basis points."""
    if len(_highs) < LOOKBACK or not _closes:
        return None
    hi = max(_highs)
    c = _closes[-1]
    return (hi - c) / hi * 10000.0


def on_batch(state, batch):
    for bar in batch["bars"]:
        if bar["symbol"] != SYMBOL:
            continue
        _highs.append(float(bar["h"]))
        _closes.append(float(bar["c"]))
        if len(_highs) > LOOKBACK:
            _highs.pop(0)
        if len(_closes) > LOOKBACK:
            _closes.pop(0)
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []
    held = state.positions.get(SYMBOL)
    if held is not None:
        value = state.value(SYMBOL, held.qty)
        tp, sl = _entry["tp"], _entry["sl"]
        # Integer-basis-point exits (exact, no float rounding at the boundary).
        if tp is not None and value * 10000 >= held.cost * (10000 + tp):
            _entry["tp"] = None
            _entry["sl"] = None
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        if sl is not None and value * 10000 <= held.cost * (10000 - sl):
            _entry["tp"] = None
            _entry["sl"] = None
            return [{"side": "sell", "symbol": SYMBOL, "qty": held.qty,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
        return []
    dip = _dip_bps()
    if dip is None:
        return []
    for min_dip, frac, tp, sl in TIERS:
        if dip >= min_dip:
            notional = int(frac * state.equity)
            notional = min(notional, state.cash, state.weight_room(SYMBOL))
            min_notional = int(state.hello["fees"]["min_notional_quote_units"])
            if notional < min_notional:
                return []
            _entry["tp"] = tp
            _entry["sl"] = sl
            return [{"side": "buy", "symbol": SYMBOL,
                     "notional_quote_units": notional,
                     "max_slippage_bps": MAX_SLIPPAGE_BPS}]
    return []


makefun_bars.run(on_batch)
