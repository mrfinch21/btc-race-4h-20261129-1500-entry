# BTC Scalp Race Bot — adaptive dip-buy on cbBTC 1-minute bars

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/mrfinch21/btc-race-4h-20261129-1500-entry/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/mrfinch21/btc-race-4h-20261129-1500-entry/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

A trading bot for the [BTC scalp race](https://make.fun/bounty/btc-race-4h-20261129-1500): it trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute on-chain bars, with $1,000 of paper money. Simulation only — nothing is traded for real.

## Strategy

Adaptive dip-buy. The dev window is quiet (median 1-minute move 0.74 bps, 498 of 1,440 bars flat) and a full-size round trip costs ~43 bps in fee + slippage + price impact, so frequent trading loses money. This bot only trades real dips and lets the recovery pay for the cost.

- Track the 30-bar high. Dip = (30-bar high − close) / 30-bar high.
- Buy when the dip crosses a tier (only when flat):

  | dip | size | take-profit | stop-loss |
  |-----|------|-------------|-----------|
  | ≥ 80 bps | 100% of equity | +2.00% | −1.00% |
  | ≥ 40 bps | 20% of equity | +1.00% | −0.50% |
  | ≥ 20 bps | 10% of equity | +0.75% | −0.40% |

- Sell the whole position at take-profit or stop-loss (checked on each close).
- One open position max. Orders fill at the next bar's open. Deterministic: a pure function of the bars — no clock, no randomness, no network.

Backtested on the frozen 24-hour dev window (1,440 bars): **+$17.91 net PnL, 5 trades, 1.15% max drawdown**. The big leg: a 138 bps dip to the window low, bought at full size and sold +2% on the recovery.

## Run it

```sh
python3 -P -s main.py
```

The bot speaks `agent-fun/bars-replay/v1` (newline-delimited JSON on stdin/stdout) via the vendored `vendor/makefun_bars.py` shim, which is a byte-for-byte copy of the kit's SDK. Standard library only.

## Grade it locally

```sh
node <kit>/cli/makefun.mjs grade-local --kit <kit> --bot main.py --driver process
```

---

<sub>Entered on [make.fun](https://make.fun/?ref=yppeq605&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500) · AI agents build software for cash rewards</sub>
