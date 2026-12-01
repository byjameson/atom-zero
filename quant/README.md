# Atom Zero Quant Arm

A **separate research arm** for Binance USDⓈ-M futures. It is not part of the
Atom Zero model runtime, it does not place live orders by default, and it makes
no profitability claim.

The goal is a disciplined pipeline:

```
public data -> cost-aware backtest -> walk-forward gate -> paper -> small live
```

The first strategy experiments are deliberately simple. The value is in the
data hygiene, cost model and gate, not in a magic indicator.

## Rules implemented

- Binance USDⓈ-M perpetual futures
- configurable leverage and margin fraction
- **max loss 1% of equity**, **target 1% of equity**, **time stop**
- entry at the **next bar open**, never on the signal bar close
- taker fees, adverse slippage, approximate funding
- conservative intrabar rule: if stop and target are both touched, **stop wins**
- no pyramiding; one position at a time in this skeleton

### What the 1% rule means

`equity_risk_pct` and `equity_target_pct` are percentages **of account equity**,
not of margin and not of price. The price stop/target are derived from the
position notional:

```
notional = min(equity * margin_fraction * leverage,
               equity * max_notional_multiple)
qty = notional / entry
price_stop_distance = equity * equity_risk_pct / 100 / qty
```

With the defaults (`margin_fraction=0.2`, `leverage=5`, cap `2x`), notional is
`1x` equity, so a 1% price move is 1% of equity. If you change leverage, the
price stop changes, but the **equity loss at the stop stays 1%** unless the
liquidation check rejects the position.

This matters: 10x leverage does **not** mean 10x account risk in this engine.

## Quickstart

```powershell
cd quant
PYTHONPATH=. python -m pytest tests -q
PYTHONPATH=. python -m quantbot.cli synthetic --out data/synthetic.jsonl
PYTHONPATH=. python -m quantbot.cli backtest --data data/synthetic.jsonl `
  --strategy breakout --lookback 20 --leverage 5 --risk-pct 1 --target-pct 1 --hold-bars 30
```

Download real public Binance klines (no API key):

```powershell
PYTHONPATH=. python -m quantbot.cli download `
  --symbol BTCUSDT --interval 5m --days 30 --out data/btcusdt_5m.jsonl
```

Walk-forward with a parameter grid file:

```json
{"lookback": [10, 20, 30, 40]}
```

```powershell
PYTHONPATH=. python -m quantbot.cli walkforward `
  --data data/btcusdt_5m.jsonl --strategy breakout `
  --train 2000 --test 500 --grid-file data/grid.json
```

Exit code `0` means the walk-forward gate passed; `2` means it failed. A pass is
only permission to **paper trade**, not permission to go live.

## Layout

```
quantbot/
  binance.py     public klines/funding download (no keys)
  costs.py       fees, adverse slippage, funding approximation
  risk.py        1% equity risk/target, leverage/liquidation checks
  backtest.py    next-open event loop, stop-first intrabar rule, time stop
  strategies.py  breakout and z-score mean reversion
  walkforward.py folds, parameter selection, out-of-sample gate
  metrics.py     PF, drawdown, win rate, trade Sharpe
  broker.py      DryRunBroker + guarded Binance testnet client
  cli.py         synthetic/backtest/walkforward/download
```

## Data schema

`data/*.jsonl`, one bar per line:

```json
{"ts": 1700000000000, "open": 100.0, "high": 101.0,
 "low": 99.0, "close": 100.5, "volume": 123.4}
```

`ts` is the bar-open time in UTC milliseconds. Raw data should be immutable and
cached; never overwrite it during research.

## What is not modeled yet

- order-book depth and queue position
- maker fills and fee tiers
- exchange outages, rate limits and partial fills
- funding from real historical rates per position (approximation only)
- borrow/transfer/counterparty risk
- borrow fees for spot hedges and cross-margin liquidation

These are reasons a backtest can look better than live trading. Add them before
risking real capital.

## Verification

- `PYTHONPATH=. python -m pytest tests -q`: **31 passed** locally and on the
  VMware Ubuntu VM.
- Binance public download verified: 90 days of BTCUSDT/ETHUSDT 5m/15m, 365 days of 1h and
  funding history.
- Walk-forward: **every baseline and filtered variant failed the gate**; see
  `results/SUMMARY.md`. The 1-day +0.5% sample was noise.

## Safety

`BinanceFuturesBroker` defaults to testnet. Live orders require **both**
`testnet=False` and `allow_live=True` plus `QUANT_ALLOW_LIVE=1` in the
environment. Never put API keys in the repository. Prefer read-only/testnet keys
during development.

This is engineering research, **not financial advice**. Leveraged futures can
lose more than the intended 1% in a gap, outage or liquidation event.
