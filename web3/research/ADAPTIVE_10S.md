# 10-second adaptive validation (2026-12-01)

Read-only research. No wallet keys, signing or live orders.

## Data

Four pools, on-chain Swap logs, 10-second bars:

| pool | venue | data |
|---|---|---:|
| FIGHT / USDT | PancakeSwap Infinity CL | 1,000-block backfill, 904 swaps |
| RIVER / USDT | PancakeSwap Infinity CL | 545 swaps |
| IDOL / WBNB | PancakeSwap V3 | 5 swaps/22 blocks at steady state |
| WBNB / USDT | PancakeSwap V2 | 191 swaps |

The first full 90-bar / 45-bar-step walk-forward used 3 windows per pool and
rejected all four:

| pool | median return | positive windows | trades |
|---|---:|---:|---:|
| WBNB / USDT | -1.07% | 0/3 | 20 |
| RIVER / USDT | -0.20% | 0/3 | 17 |
| FIGHT / USDT | -0.97% | 0/3 | 34 |
| IDOL / WBNB | -0.19% | 0/3 | 16 |

## Adaptive out-of-sample test

Protocol: each fold selects the best configuration on a 60-bar training window
from a 48-cell grid (lookback 5/10/20, trail 0.5/1.0, hard 0.3/0.5, breakout /
momentum / mean-reversion with 0.1/0.3 dip), then applies that exact
configuration to the next 30-bar test window. Step = 30 bars.

| pool | positive folds | median test | mean test | test trades | passed |
|---|---:|---:|---:|---:|---|
| FIGHT / USDT | 1/6 | -0.025% | -0.010% | 6 | no |
| RIVER / USDT | 1/6 | -0.169% | -0.150% | 20 | no |
| IDOL / WBNB | 1/5 | -0.007% | -0.003% | 5 | no |
| WBNB / USDT | 0/6 | -0.164% | -0.156% | 10 | no |

Selection does not generalize: the best in-sample cell is usually negative in
the next window. Fewer than one third of folds are positive on every pool.

## Conclusion

At 10 seconds, on public BSC data, the simple technical grid has no robust
out-of-sample edge after fees and slippage. This is a **negative result**, not a
live candidate. The next web3 branch should target a different edge:
cross-venue same-token spreads, maker/MEV-aware execution, or CEX-DEX
dislocations — not more parameter tuning on the same series.

Reproduce:

```powershell
python -m dexresearch.cli adaptive-trades `
  --input data/trades/10s/4b9e1b813f7c31024df7.jsonl `
  --pool "FIGHT / USDT" --fee-bps 5 --slippage-bps 10
```
