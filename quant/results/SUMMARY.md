# Quant baseline results (2026-12-01)

> **FROZEN**: Binance quant work stopped by user request; kept for reference.

First honest walk-forward run of the `quant/` arm. **No strategy passed.** The
result is useful: it shows the cost/win-rate wall before any live discussion.

## Setup

- Data: Binance USDT-margined public klines; 365 days for 1h and 90 days for
  5m/15m
  - BTCUSDT 5m: 25,920 bars
  - ETHUSDT 5m: 25,920 bars
  - BTCUSDT 15m: 8,640 bars
  - BTCUSDT/ETHUSDT 1h: 8,760 bars (365 days)
- Costs: taker **4 bps** + adverse slippage **1 bp**; funding 0 (not replayed yet)
- Risk: **1% equity target / 1% equity stop**, 20% margin, 5x leverage,
  2x notional cap -> 1x equity notional, time stop 30 bars
- Walk-forward: 5m train 3,000 / test 750; 15m train 2,000 / test 500;
  1h train 3,000 / test 750
- Grids:
  - breakout lookback `[10, 20, 30, 40]`
  - mean reversion window `[20, 40, 60]`, entry z `[1.5, 2.0, 2.5]`, exit 0.5

## Results

| run | trades | win rate | return | PF | max DD | positive folds | gate |
|---|---:|---:|---:|---:|---:|---:|---|
| BTC 5m breakout | 582 | 35.4% | **-75.9%** | 0.606 | 77.8% | 20% | fail |
| BTC 5m mean reversion | 517 | 48.2% | **-45.0%** | 0.711 | 49.1% | 30% | fail |
| ETH 5m breakout | 600 | 40.8% | **-51.6%** | 0.758 | 55.5% | 23% | fail |
| ETH 5m mean reversion | 563 | 48.1% | **-57.0%** | 0.723 | 58.8% | 27% | fail |
| BTC 15m breakout | 203 | 41.4% | **-32.1%** | 0.664 | 33.8% | 23% | fail |
| BTC 15m mean reversion | 146 | 45.2% | **-14.3%** | 0.769 | 20.2% | 38% | fail |
| BTC 15m filtered breakout | 128 | 43.0% | **-17.0%** | 0.707 | 17.7% | 23% | fail |
| ETH 15m filtered breakout | 164 | 52.4% | **-2.9%** | 0.962 | 10.2% | 46% | fail |
| ETH 15m filtered, half-cost sensitivity | 169 | 51.5% | **+0.9%** | 1.012 | 8.5% | 46% | fail |
| BTC 15m funding overlay | 128 | 43.0% | **-17.0%** | 0.707 | 17.7% | 23% | fail |
| ETH 15m funding overlay | 165 | 52.1% | **-4.2%** | 0.945 | 10.2% | 46% | fail |
| BTC 15m filtered, 2:1 target | 112 | 33.0% | **-24.8%** | 0.578 | 24.8% | 23% | fail |
| ETH 15m filtered, 2:1 target | 115 | 40.0% | **-7.3%** | 0.887 | 16.6% | 46% | fail |
| BTC 15m trend 3R | 82 | 34.1% | **-2.5%** | 0.886 | 6.9% | 54% | fail |
| ETH 15m trend 3R | 89 | 27.0% | **-4.7%** | 0.832 | 5.6% | 46% | fail |
| BTC 15m trend 2R | 104 | 36.5% | **-3.5%** | 0.869 | 7.6% | 62% | fail |
| ETH 15m trend 2R | 104 | 30.8% | **-6.2%** | 0.817 | 10.0% | 46% | fail |
| BTC 1h breakout (365d) | 239 | 47.7% | **-27.5%** | 0.786 | 28.0% | 29% | fail |
| BTC 1h filtered (365d) | 179 | 49.7% | **-14.2%** | 0.847 | 20.1% | 43% | fail |
| ETH 1h breakout (365d) | 243 | 47.3% | **-31.4%** | 0.766 | 37.7% | 29% | fail |
| ETH 1h filtered (365d) | 167 | 45.5% | **-28.7%** | 0.704 | 31.4% | 14% | fail |

Fees alone were **$1,159-$4,766** per run on $10k starting equity. The
break-even win rate for a 1% target / 1% stop with ~0.1% round-trip cost is
roughly **54-56%**; every baseline is below that.

The 15m runs are less bad than 5m because they trade less, but still fail
return, profit factor and positive-fold criteria. The trend/volatility-filtered
breakout improves BTC 15m from -32.1% to -17.0% and ETH 15m from -14.3% to
-2.9%, but neither reaches the gate. Halving costs on ETH 15m filtered turns
the return slightly positive (+0.9%, PF 1.012), yet only 46% of folds are
positive and PF is below 1.10. That is fee-dependence, not a robust edge.

The 1h/365-day runs also fail: the filter helps BTC 1h (-27.5% ->
-14.2%) but not enough, and ETH 1h is worse. Win rates stay around 45-50%,
below the ~54-56% break-even for a 1%/1% profile after costs.

A funding-crowding overlay did not rescue the filtered breakout (ETH -4.2%,
BTC -17.0%). A 2:1 target/1% stop profile was also worse: the win rate fell
to 33-40%, so the larger target did not pay for the lower hit rate.

No strategy in this run is cleared for paper trading.

## What this means

- The naive breakout/mean-reversion skeleton has **no edge** after costs on this
  sample. Do not paper- or live-trade it.
- Fees and choppy regimes dominate a 1% target/stop profile at 5m.
- The walk-forward gate correctly rejected every run, including the one with a
  positive-looking 1-day sample earlier (+0.5%); that was noise.

## Next pre-registered hypotheses

Test one at a time, keep all results, no cherry-picking:

1. ~~Simple trend/volatility filter~~ **tested**: improved results but still
   failed; do not tune the same 90-day window further.
2. ~~Higher timeframe~~ **tested**: 1h/365d also failed; do not keep
   searching indicators on the same data.
3. **Maker/limit entries**: lower fees, but model queue/fill risk honestly.
4. **Funding/basis**: delta-neutral carry rather than directional 1% scalps.
5. **Asymmetric profile**: e.g. 2% target / 1% stop, only if the user approves
   changing the 1%/1% rule.

Use a fresh out-of-sample window or paper trading; do not optimize on this
90-day sample and call it validation.


## After removing the 1% rule

The user removed the hard 1%/1% rule. The new default is risk-first trend:
0.5% equity risk, 1.5% equity target (3R), 20% margin, 2.5x, 60-bar time stop.
That is 1% price stop / 3% target with 0.5x equity notional.

Results still fail: BTC 15m 3R -2.5% (PF 0.886), ETH 15m 3R -4.7% (PF 0.832);
2R is also negative. Drawdowns are much smaller than the 1% scalps, but there is
no entry edge. Relaxing the profit target did not create one.

## Funding carry snapshot

365-day funding history:

| symbol | events | mean/8h | annualized mean | positive share |
|---|---:|---:|---:|---:|
| BTCUSDT | 1,095 | 0.003228% | **3.53%** | 77.6% |
| ETHUSDT | 1,095 | 0.002161% | **2.37%** | 72.4% |

A delta-neutral short-perp/long-spot carry earns this funding minus hedge,
fees, basis and execution risk. At ~2-3.5% annualized it is thin; leverage can
raise return on margin but adds liquidation/basis risk. It is a separate,
lower-risk research path, not a replacement for a directional edge.

## Conclusion

No strategy in this repository has passed the walk-forward gate. Do not paper-
or live-trade any of them. The next edge must come from a different source:
funding/basis carry, market making/order-flow, or cross-sectional relative
value, not more indicator tuning on the same 90-day window.


## Funding carry after fees

Delta-neutral short-perp/long-spot model, 365-day funding, entry when the
8h rate is above threshold, exit below it. Price PnL assumed perfectly hedged
(no basis/borrow/liquidation model).

| symbol | entry rate | fees/leg | leverage | trades | funding | fees | net return |
|---|---:|---:|---:|---:|---:|---:|---:|
| BTC | 0.010% | 4 bps | 1x | 20 | .77 | .00 | **-1.30%** |
| ETH | 0.010% | 4 bps | 1x | 25 | .69 | .00 | **-2.55%** |
| BTC | 0.010% | 2 bps | 1x | 20 | .77 | .00 | **+0.30%** |
| BTC | 0.010% | 2 bps | 3x | 20 | .32 | .00 | **+0.89%** |
| ETH | 0.010% | 2 bps | 1x | 25 | .69 | .00 | **-0.55%** |
| ETH | 0.010% | 2 bps | 3x | 25 | .08 | .00 | **-1.66%** |

At realistic taker fees (4 bps per leg) carry is negative. Even with 2 bps per
leg, BTC is only +0.30% at 1x (+0.89% at 3x) and ETH is negative. Funding alone
is not enough to fund Vast; it is a low-risk research path, not a solution.
