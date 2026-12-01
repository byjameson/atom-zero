# Cross-venue RIVER spread at 10 seconds (2026-12-01)

Read-only research. No wallet keys, signing or live orders.

## Pools

| leg | venue | fee | address |
|---|---|---:|---|
| A | PancakeSwap Infinity CL | 0.007% (5 bps) | `0x35c765...` |
| B | PancakeSwap V3 | 0.25% (25 bps) | `0xb249b6...` |

Both are RIVER/USDT. The 10-second collector read the on-chain Swap logs and
built a price series oriented to USDT per RIVER.

## Result

- Common 10s bars: **44**
- Mean spread: **0.0073%** (0.73 bps)
- Median spread: **0.0101%** (1.01 bps)
- Max absolute spread: **0.431%** (43.1 bps)
- Positive snapshots: 23/44
- Assumed costs: 5 bps + 25 bps fees + 2 x 10 bps slippage = **50 bps**
- Net edge at the best snapshot: **-23.31 bps**
- Passed: **false**

The price difference is real but small and short-lived; the median is 1 bp while
round-trip costs are 50 bps. The single widest 43 bps print is still below the
cost line and is not a repeatable edge.

## Reproduce

```powershell
python -m dexresearch.cli cross-venue-spread `
  --a data/trades/10s/35c765765132d9ba9406.jsonl `
  --b data/trades/10s/b249b6e4ac29301f6809.jsonl `
  --fee-a-bps 5 --fee-b-bps 25 --slippage-bps 10
```

## Next

- Add the Uniswap V3 RIVER pool and the 0.01% Pancake pool only if their
  liquidity is usable; both currently look too thin.
- Measure maker/limit execution and gas, not only taker fees.
- Keep this branch paper-only until a spread exceeds fees plus a safety margin
  across many consecutive snapshots.
