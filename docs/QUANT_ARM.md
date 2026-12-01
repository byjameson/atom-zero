# Quant arm: Binance futures research plan

> **STATUS: FROZEN (2026-12-01).** The user asked to stop Binance quant work and
> focus on web3. Kept as a negative-results archive; no further strategy tuning.

Date: 2026-12-01

This is a separate research arm, independent of the Atom Zero model runtime. It
does not promise profit, does not use the LLM to predict prices, and does not
submit live orders by default.

## Objective

Find a **net-of-cost positive-expectancy** short-term system on Binance USDⓈ-M
perpetual futures, with hard per-trade walls:

- **risk-first default**: 0.5% equity risk, 1.5% equity target (3R), 60-bar
  time stop, 20% margin, 2.5x leverage
- the user removed the old hard **1% profit / 1% loss** rule; stops/targets are
  now configurable
- leverage and margin are configurable and capped

The risk/target values are **equity percentages**, not margin percentages and
not price percentages. Price stops are derived from position notional:

```
notional = min(equity * margin_fraction * leverage,
               equity * max_notional_multiple)
price_stop = equity * risk_pct / 100 / qty
```

With the defaults, notional is `0.5x` equity -> price stop `1%`, target `3%`.
This is a trend profile, not a 1% scalp. Raising leverage changes the price
distance, not the account loss at the stop (unless liquidation is closer).

## Data

- Binance USDⓈ-M public endpoints, no API key:
  - `GET /fapi/v1/klines` (max 1,500 bars per call)
  - `GET /fapi/v1/fundingRate`
- UTC millisecond timestamps; raw JSONL is immutable and cached
- Verified live: 288 BTCUSDT 5m bars for 1 day downloaded successfully
- Store `ts, open, high, low, close, volume`; keep funding separately

## Backtest assumptions

- signal at bar close -> entry at **next bar open**
- taker fee 4 bps default; adverse slippage 1 bp default
- funding approximation; real funding-rate replay is a next step
- if stop and target are touched in the same bar, **stop wins**
- gaps fill at the bar open, not the stop price
- one position at a time; no pyramiding in the skeleton
- liquidation check rejects a stop that is beyond the liquidation price

## Walk-forward gate

Parameters are selected only on the in-sample window; the next untouched window
is scored. The gate defaults:

- at least **30 OOS trades**
- net profit factor >= **1.10**
- max drawdown <= **20%**
- OOS return > **0**
- at least **60%** of folds positive

These are screening thresholds, not a promise. A pass only permits paper
trading. Multiple-testing is recorded (`configs_evaluated`) but a full deflated
Sharpe / probability-of-backtest-overfitting correction is still to add.

## Paper -> small live criteria

1. Walk-forward gate passes on at least two different market regimes.
2. Two to four weeks of paper trading with fills/slippage close to the model.
3. Start live with the smallest exchange minimum and **1x effective notional**
   until 50+ live trades.
4. Scale only if live slippage, fees and drawdown stay inside the backtest
   envelopes; otherwise retire the strategy.
5. Kill switch: daily loss limit, API error limit, exchange outage handling.

## Commands

```powershell
cd quant
PYTHONPATH=. python -m pytest tests -q
PYTHONPATH=. python -m quantbot.cli download `
  --symbol BTCUSDT --interval 5m --days 30 --out data/btcusdt_5m.jsonl
PYTHONPATH=. python -m quantbot.cli backtest `
  --data data/btcusdt_5m.jsonl --strategy breakout --lookback 20 `
  --leverage 2.5 --risk-pct 0.5 --target-pct 1.5 --hold-bars 60
PYTHONPATH=. python -m quantbot.cli walkforward `
  --data data/btcusdt_5m.jsonl --strategy breakout `
  --train 2000 --test 500 --grid-file data/grid.json
```

## Code layout

`quant/quantbot/`:

- `binance.py` public data
- `costs.py` fees, slippage, funding
- `risk.py` equity-based sizing and liquidation checks
- `backtest.py` event loop
- `strategies.py` breakout and mean reversion
- `walkforward.py` folds, parameter selection, OOS gate
- `metrics.py` PF, drawdown, Sharpe, fees
- `broker.py` dry-run + guarded Binance testnet client
- `cli.py` research commands

## Status

- Package: `quant/quantbot`, tests: `quant/tests`
- **36 tests passed** locally and on the VMware Ubuntu VM
- Binance 90-day BTCUSDT/ETHUSDT 5m and 15m, plus 365-day 1h data
- Walk-forward: all baselines and the filtered breakout failed; filtered
  breakout improved BTC 1h but still lost. See `quant/results/SUMMARY.md`
- Live orders disabled by default; testnet requires explicit credentials

## Honest limits

- A fixed 1% target / 1% stop with fees and slippage needs a real edge; most
  indicator combinations lost after costs in our tests.
- Leverage increases liquidation risk and funding drag; it does not create
  edge.
- Short-term crypto is adversarial and non-stationary; a strategy must be
  retired when its OOS edge decays.
- This is engineering research, **not financial advice**. Never risk money you
  cannot lose.
