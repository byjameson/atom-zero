# BSC Monitor & Paper Book Analysis — 2026-12-01

**Scope:** read-only analysis of the existing web3 research data in `web3/data/`.
No wallet keys, no signing, no live orders, no code changes. This report is the
only new file.

**Data analyzed**

| File | Rows | Venues | Window (UTC) |
|---|---:|---:|---|
| `data/bsc_monitor_smoke.jsonl` | 3 | 2 | 2026-12-01 13:55:54 – 13:56:01 |
| `data/bsc_monitor_20261201.jsonl` | 89 | 2 | 2026-12-01 13:56:10 – 14:14:22 |
| `data/bsc_monitor_multi_20261201.jsonl` | 76 | 3 | 2026-12-01 14:14:37 – 14:31:48 |
| `data/bsc_monitor_5v_20261201.jsonl` | 110 | 5 | 2026-12-01 14:31:58 – 15:01:49 |
| `data/paper_book.json` | 76 trades | — | 2026-07-31 09:00 – 2026-12-01 04:00 |
| `data/paper_forward.json` | 0 trades | — | initialized 2026-12-01 15:00 |

The five-venue run is the main monitor sample. The earlier 2-venue and 3-venue
files are sequential segments with different venue sets and sampling cadence, so
they are useful context but are not directly comparable.

## Bottom line

- **Five-venue WBNB/USDT:** 110 snapshots, **0 profitable**. Net was
  **-$0.3595 / -$0.3292 / -$0.3024** (min/median/max). Zero recorded RPC errors.
- **No size or gas fix:** gross profit was negative in all 110 snapshots. Even at
  zero gas and infinitesimal size, the most generous independent bound — widest
  raw spot basis **29.70 bps** combined with the cheapest **40 bps** v2 fee — is
  still **-10.38 bps**; the best actual zero-size result was **-15.95 bps**. Only
  a lower fee tier or a wider basis could change the sign. This is inference from
  stored reserves, not a new quote.
- **Paper book:** 76 closed trades, **23.7% win rate** on stored PnL (22.4% after
  the omitted entry fee), average **-$32.46** all-in, median **-$72.86**,
  **-24.67%** return, profit factor **0.49**, max drawdown **27.4%**. FIGHT is the
  only positive symbol, but its median trade is negative.
- **No forward evidence:** `paper_forward.json` is flat at $10,000 with **0
  trades**. The 76-trade book is a historical replay, not a forward track record.
- **Three next branches:** (1) stop tuning v2 WBNB/USDT size/gas and test a
  lower-fee/different market; (2) fix the paper-book accounting/labeling and run a
  true forward paper test; (3) block-pin multi-venue snapshots to audit stale
  reserves. All are paper-only.

`bps` below means basis points of trade notional (1 bp = 0.01%); `$` figures are
the monitor's USD net values unless stated otherwise.

## 1. Five-venue monitor

### 1.1 Headline

| Metric | Value |
|---|---|
| Snapshots | **110** |
| Window | 2026-12-01 14:31:58Z – 15:01:49Z (29m51s) |
| Cadence | 15–20s, median 16s |
| Profitable snapshots | **0 (0.00%)** |
| Net profit min | **-$0.359514** at 14:39:23Z |
| Net profit median | **-$0.329171** |
| Net profit max | **-$0.302369** at 14:57:26Z |
| Mean / stdev | -$0.329279 / $0.014125 |
| First → last | -$0.335809 → -$0.315190 |
| Best pair (stored) | `biswap_v2/pancake_v2`, **110/110** |
| Worst pair (reconstructed) | `apeswap_v2/bakery_v2`, **110/110** |
| RPC errors | **0/110 snapshots (0.00%)**, 0/550 venue reads |
| Trade size | 0.1 WBNB every snapshot; gas $0.0900 |

These figures match the README's 5-venue check (`110 snapshots, 0 profitable,
best -$0.3024, 0 RPC errors`). The distribution is tight: every snapshot is
between -$0.302 and -$0.360 net, and the best snapshot was still $0.3024 below
break-even.

**"Best pair" frequency is not evidence of edge.** The JSON records an
unordered pair label (`biswap_v2/pancake_v2`) even when the trade direction
flips. Direction was BiSwap→Pancake in 59 snapshots and Pancake→BiSwap in 51.
The same two deepest pools always produced the least-bad result; this is a
depth/fee ranking, not a recurring arbitrage.

**Rescan validation:** re-quoting all 10 unordered pairs from the stored reserves
with the same v2 formula reproduced the stored best exactly (maximum absolute
difference `5.6e-17`, 0/110 mismatches). That makes the pair/size tables below
consistent with the monitor's own accounting.

### 1.2 Pair ranking at 0.1 WBNB

These are the best direction for each unordered pair, averaged over all 110
snapshots. Values are net USD at 0.1 WBNB, using stored reserves and the
monitor's $0.09 gas / $560 WBNB assumptions.

| Pair (best direction) | Combined fee | Mean net | Worst snapshot |
|---|---:|---:|---:|
| `biswap_v2/pancake_v2` | 45 bps | **-$0.3293** | -$0.3595 |
| `biswap_v2/mdex_v2` | 50 bps | -$0.4648 | -$0.4976 |
| `mdex_v2/pancake_v2` | 55 bps | -$0.4865 | -$0.5082 |
| `bakery_v2/biswap_v2` | 50 bps | -$0.6786 | -$0.7207 |
| `bakery_v2/pancake_v2` | 55 bps | -$0.6915 | -$0.7388 |
| `bakery_v2/mdex_v2` | 60 bps | -$0.8112 | -$0.8736 |
| `apeswap_v2/biswap_v2` | 40 bps | -$2.0004 | -$2.0401 |
| `apeswap_v2/pancake_v2` | 45 bps | -$2.0065 | -$2.0552 |
| `apeswap_v2/mdex_v2` | 50 bps | -$2.1210 | -$2.1789 |
| `apeswap_v2/bakery_v2` | 50 bps | **-$2.3847** | -$2.4039 |

`best_pair` is the only pair field stored in the JSON; the worst-pair count is my
reconstruction from the five venue reserves (ranking all 10 pairs), not a stored
field.

The cheapest-fee pair (`apeswap_v2/biswap_v2`, 40 bps) still has a net loss of
about $2.00 per 0.1 WBNB, far worse than the deep pairs, because ApeSwap is tiny.
Fees and depth both matter; the winner is the two deepest pools with a low
combined fee, not the pair with the widest headline spot difference.

Median venue depth during the run explains the ranking:

| Venue | Fee | Median WBNB | Median USDT depth |
|---|---:|---:|---:|
| `pancake_v2` | 25 bps | 13,375.7 | ~$7.50M |
| `biswap_v2` | 20 bps | 313.7 | ~$176.0k |
| `mdex_v2` | 30 bps | 50.2 | ~$28.2k |
| `bakery_v2` | 30 bps | 16.2 | ~$9.06k |
| `apeswap_v2` | 20 bps | 3.14 | ~$1.76k |

### 1.3 How the spread evolved

| Window | Mean net | Mean Pancake–BiSwap basis | Mean WBNB |
|---|---:|---:|---:|
| 0–5 min | -$0.3288 | -3.38 bps | 560.29 |
| 5–10 min | -$0.3453 | +0.72 bps | 558.62 |
| 10–15 min | -$0.3392 | -3.70 bps | 559.94 |
| 15–20 min | -$0.3296 | -5.43 bps | 562.77 |
| 20–25 min | -$0.3190 | +5.96 bps | 563.66 |
| 25–30 min | -$0.3144 | +8.16 bps | 563.59 |

- The loss widened early (worst 5-minute bucket: -$0.3453), then narrowed late
  (best bucket: -$0.3144). The single best snapshot was -$0.3024 at 14:57:26Z.
- The Pancake–BiSwap basis moved from **+4.31 bps** at the start to **+8.02 bps**
  at the end, with a range of **-7.27 to +10.32 bps**. It never approached the
  45 bps combined fee.
- Raw five-venue max–min spot spread was 3.56–29.70 bps (median 14.27 bps). This
  is not the same as executable edge: the wide marks are often on shallow
  high-fee venues, and the best actual after-fee pair/time still lost 15.95 bps
  at zero size.
- WBNB rose from ~559.6 to ~563.0 USDT (~0.6%) over the run. Net loss correlated
  with the price level descriptively (Pearson r ≈ 0.74), but the time trend is
  weak (R² ≈ 0.29 on 110 autocorrelated points). Do not read a 30-minute
  co-movement as a tradable regime signal.

The useful conclusion is not "the spread improved"; it is that even the best
moment was still ~54 bps below break-even on a $56 notional.

### 1.4 All monitor files

| File | Venues | Rows | Profitable | Min | Median | Max | Errors |
|---|---:|---:|---:|---:|---:|---:|---:|
| `bsc_monitor_smoke` | 2 | 3 | 0 | -$0.2503 | -$0.2503 | -$0.2502 | 0 |
| `bsc_monitor_20261201` | 2 | 89 | 0 | -$0.3596 | -$0.3398 | **-$0.2089** | 0 |
| `bsc_monitor_multi_20261201` | 3 | 76 | 0 | -$0.3595 | -$0.3371 | -$0.3206 | 0 |
| `bsc_monitor_5v_20261201` | 5 | 110 | 0 | -$0.3595 | -$0.3292 | -$0.3024 | 0 |
| **All files** | 2–5 | **278** | **0** | **-$0.3596** | **-$0.3341** | **-$0.2089** | **0** |

All 278 snapshots used `biswap_v2/pancake_v2` as the best pair. The 2-venue file
has the best single snapshot (-$0.2089), but it covers a different window and
fewer venues; adding venues did not create a positive opportunity. The combined
timeline is continuous (278 unique timestamps, maximum gap 20s, no gap >60s);
cadence is 3–4s in the smoke segment and 12–20s in the main runs.

## 2. Could any realistic fee/gas threshold or size make it positive?

**This section is inference from the stored reserves and stored net values. It is
not a new quote, router call, fork simulation, or live order.** The same
constant-product formula and the monitor's assumptions are used: 0.1–10 WBNB
grid, $0.09 gas, $560/WBNB valuation.

### 2.1 Cost decomposition at 0.1 WBNB

At 0.1 WBNB the notional is **$56.00**. The stored net decomposes as:

| Component | Median | Range |
|---|---:|---:|
| Gross after pool fees + AMM impact | **-42.71 bps** (-$0.2392) | -48.13 to -37.92 bps |
| Gas | **-16.07 bps** (-$0.0900) | fixed |
| Net | **-58.78 bps** (-$0.3292) | -64.20 to -53.99 bps |

Gross profit was negative in **110/110** snapshots: maximum gross was
**-$0.2124**, minimum **-$0.2695**. Zero gas would still leave a loss of at
least $0.2124. Gas is only about 16 bps of the ~59 bps net loss; the fee/impact
wedge is the blocker.

### 2.2 The zero-size upper bound

For a buy on venue A and sell on venue B, as trade size goes to zero the AMM
impact vanishes:

```text
gross_return(0) = (1 - f_A) * (1 - f_B) * (S_B / S_A) - 1
```

Across all 110 snapshots, all 10 pairs and both directions:

- the widest raw pair-level spot basis was **29.70 bps**;
- the cheapest possible combined v2 fee was **40 bps** (BiSwap 20 + ApeSwap or
  Bakery 20);
- even combining those two independent bests, which may not co-occur, gives
  `(0.998 * 0.998 * 1.0029702) - 1 = -10.38 bps`;
- the best actual zero-size pair/time after fees was **-15.95 bps** (14:49:39Z,
  ApeSwap→BiSwap).

The widest basis occurred on ApeSwap/MDEX (50 bps combined), so it was not the
best after-fee trade at zero size; the best zero-size after-fee combination was
ApeSwap/BiSwap (40 bps on a 24.11 bps basis). At 0.1 WBNB, ApeSwap's ~$1.8k depth
makes that same pair lose about $2.00; the zero-size ranking is not executable at
size. Larger size only worsens the execution rate in constant-product pools, and
gas only subtracts more. So **no trade size, no gas assumption, and no pair in
this dataset could have produced a positive net result** given these stored spot
prices and fee tiers. The only ways to change the sign are a lower fee tier or a
wider spot basis.

The recorded best pair (Pancake/BiSwap, 45 bps) had a maximum basis of only
**10.32 bps**. Its zero-size gross return at that moment was
`(0.9975 * 0.998 * 1.001032) - 1 = -34.68 bps`; it would need a basis above
**45.15 bps** just to break even before gas.

### 2.3 Fee and gas thresholds

- **Pancake/BiSwap:** total fee would need to fall below **~10.3 bps** (roughly
  5.2 bps per leg) to break even at the best observed basis, before gas. Current
  fee is 45 bps.
- **Widest raw basis (29.70 bps):** even the cheapest 40 bps fee combination is
  about 10.4 bps short before gas. To reach zero gross on that basis, total fee
  would need to fall below **~29.7 bps** (roughly 15 bps per leg), still below the
  cheapest 40 bps v2 combination. The best actual after-fee result is -15.95 bps.
- **Gas:** reducing gas to zero does not help; the gross result is already
  negative in every snapshot. There is no realistic gas threshold that fixes
  this.
- **Zero-fee thought experiment:** even at zero fees, the median Pancake/BiSwap
  basis was negative (-2.43 bps), so the median would still lose; only the best
  few moments had a positive basis, and at 0.1 WBNB ($56 notional) those are not
  enough to cover the $0.09 gas.

This is why the answer is **no**: the dataset does not contain a fee/gas/size
combination that makes the five-venue v2 WBNB/USDT arb positive. A low-fee v3
tier (e.g., 5 bps, if available), a CEX–DEX dislocation, or a different market
could be a different question; this data cannot test those.

### 2.4 Size sensitivity

Global best net across all snapshots and all pairs at each fixed size:

| Size (WBNB) | Notional @ $560 | Best net |
|---:|---:|---:|
| 0.001 | $0.56 | -$0.0911 |
| 0.01 | $5.60 | -$0.1087 |
| 0.05 | $28.00 | -$0.1916 |
| 0.1 | $56.00 | -$0.3024 |
| 0.5 | $280.00 | -$1.5147 |
| 1.0 | $560.00 | -$3.8437 |
| 5.0 | $2,800.00 | -$54.5128 |
| 10.0 | $5,600.00 | -$195.5407 |

Smaller size reduces the dollar loss but converges to the **-$0.09 gas floor**;
it never becomes positive because the gross return is negative. Larger size
scales the loss because price impact grows. The scanner's recorded best was 0.1
WBNB in **110/110** snapshots; it never chose a larger size. The monitor's own grid
starts at 0.1 WBNB, so the 0.001–0.05 rows are inference, not stored scans; 0.001
WBNB is also not a realistic executable size, only an asymptote check.

## 3. Paper book

`paper_book.json` contains 76 closed trades, no open positions, final equity
**$7,533.0266**. The stored `trades[].pnl` includes exit fee and slippage but
**excludes the 50 bps entry fee**, which `paper_book.py` deducts directly from
equity. To measure strategy performance, the table below shows both the stored
trade PnL and an **all-in** figure that subtracts the inferred 50 bps entry fee
from each trade.

### 3.1 Overall performance

| Metric | Stored trade PnL | All-in (incl. 50 bps entry fee) |
|---|---:|---:|
| Trades | 76 | 76 |
| Wins / losses | 18 / 58 | **17 / 59** |
| Win rate | 23.68% | **22.37%** |
| Average PnL | -$28.2555 | **-$32.4602** |
| Median PnL | -$69.0660 | **-$72.8551** |
| Best trade | +$354.5190 | +$349.9733 |
| Worst trade | -$239.0566 | -$243.8385 |
| Total PnL | -$2,147.4202 | **-$2,466.9734** |
| Profit factor | 0.5274 | **0.4850** |
| Final equity | — | **$7,533.0266** |
| Return on $10,000 | — | **-24.67%** |

Reconciliation: the 76 entry fees sum to **$319.5532** (exact 319.5531843;
range $3.60–$5.00 per trade, median $4.2162).
`10,000 + sum(pnl) - 319.5531843 = 7,533.0265692927`, matching the stored
`7,533.026569292704` to rounding (`1.8e-12`). The all-in figures are therefore
the ones that reconcile with the book; summing the stored `pnl` alone
understates the loss by $319.55 and overstates the win rate by one trade.

### 3.2 Performance by symbol

All-in PnL (stored `pnl` minus 50 bps entry fee):

| Symbol | Trades | Wins | Win rate | All-in PnL | Avg | Median | Best | Worst | Stored PnL |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| AGT | 35 | 6 | 17.14% | **-$1,555.4717** | -$44.4420 | -$97.6701 | +$349.9733 | -$243.8385 | -$1,393.5239 |
| FIGHT | 20 | 7 | **35.00%** | **+$98.1184** | +$4.9059 | -$62.8331 | +$260.7620 | -$86.2001 | +$172.5091 |
| RIVER | 21 | 4 | 19.05% | **-$1,009.6201** | -$48.0771 | -$85.1577 | +$205.3673 | -$144.4282 | -$926.4055 |
| **Total** | **76** | **17** | **22.37%** | **-$2,466.9734** | **-$32.4602** | **-$72.8551** | **+$349.9733** | **-$243.8385** | **-$2,147.4202** |

FIGHT is the only positive symbol, but its median trade is **-$62.83** and its
positive total is carried by a few winners (+$260.76, +$199.55, +$176.93). AGT
and RIVER are clearly negative. This is not a broad, stable per-trade edge; it is
one symbol with a favorable tail.

Monthly all-in PnL:

| Month | Trades | All-in PnL |
|---|---:|---:|
| 2026-08 | 12 | -$439.36 |
| 2026-09 | 15 | -$620.44 |
| 2026-10 | 20 | -$366.58 |
| 2026-11 | 25 | -$1,062.17 |
| 2026-12 | 4 | +$21.57 (partial) |

The losing pattern persists across months; December is only four trades and is
not evidence of a recovery.

### 3.3 Exit reasons, holding time, and drawdown

**Exit reason distribution:** `trailing` 76 (100%), `hard` 0 (0%).

**Important caveat:** the stored label is not informative. In
`paper_book.py` the stop is
`max(peak*(1-trail_pct), entry*(1-hard_stop_pct))`, and the reason is
`"trailing" if stop >= entry*(1-hard_stop_pct) else "hard"`. Because of the
`max()`, the condition is always true, so `"hard"` is unreachable. The risk stop
itself still uses the correct max, so PnL is not necessarily wrong; only the
label is. One cannot infer from this file how many exits were hard stops.

**Holding time:** mean 67.05 hours, median 25 hours, min 1 hour, max 517 hours
(~21.5 days). The long tail ties up capital for weeks.

**Max drawdown (closed-trade equity curve, trades ordered by exit):**

- initial equity: $10,000
- peak: **$10,073.9178** on 2026-08-01 15:00Z
- max drawdown: **$2,760.4202 / 27.40%**
- trough: **$7,313.4976** on 2026-11-25 15:00Z
- final: $7,533.0266

The trough is 26.87% below the starting $10,000. An event-based check (entry
fees at entry, PnL at exit) gives $2,759.02 / 27.40% at 2026-11-29 09:00Z, so the
overlapping-position ordering does not change the conclusion. Using only stored
trade PnL would show a smaller max drawdown (24.67%, $2,486.54).

### 3.4 Is there any forward evidence?

**No.** `paper_forward.json` contains:

- equity: **$10,000.00**
- trades: **0**
- positions: **{}**
- `last_ts`: all three pools at **2026-12-01 15:00:00Z**

The 76-trade book is a historical replay from 2026-07-31 to 2026-12-01. The
forward state was initialized after the replay at the latest candle and has not
produced a single forward trade. `research/REPORT.md` also reports 0 paper
trades. There is **no forward track record** for this strategy yet.

## 4. Data quality issues

Ordered roughly by impact on the conclusions.

| Issue | Evidence | Impact |
|---|---|---|
| **Stale/frozen venue reserves** | In the 5v run, Pancake has 110 unique reserve states, but BiSwap 32, MDEX 18, ApeSwap 12, Bakery 7. Longest identical run: Bakery 48 snapshots (~13 min), BiSwap 30 (~8 min). In the 3v run, BiSwap has 3 unique states/76 and a 70-snapshot identical run; MDEX 2/76 and 71. | Quotes on those venues are not continuously fresh. This can be low activity or cached reads; there is no block number in the JSON to distinguish. Stale marks can bias a cross-venue scan in either direction. |
| **Paper entry fee omitted from trade PnL** | `sum(trades[].pnl) = -$2,147.42`, but equity delta is -$2,466.97; the $319.55 difference is exactly 50 bps of entry notional. | Summing trade PnL understates the loss, overstates win rate (18 vs 17 wins), and understates max drawdown (24.67% vs 27.40%). |
| **Exit reason label cannot distinguish hard stops** | `stop = max(trailing, hard)` makes the `"hard"` branch unreachable; all 76 are `"trailing"`. | Exit-reason distribution is uninformative; do not conclude hard stops never happened. |
| **Fixed cost/valuation assumptions** | Gas fixed at $0.09; WBNB valued at $560 while pool spot ranged ~$558.3–$564.3; only 0.1–10 WBNB grid, in 0.1 steps. | Net USD is approximate at <1%; sub-0.1 sizes are not tested by the monitor. No fee/gas sensitivity is stored. |
| **No executable-path data** | No block numbers, tx hashes, mempool/MEV data, router simulation, transfer-tax check, or failed-transaction data. | The scan is an AMM-math estimate, not proof of an executable fill. WBNB/USDT are safe tokens, but sandwich/MEV and latency are not modeled. |
| **`best_pair` is an unordered label** | Always `biswap_v2/pancake_v2`, while direction flips 59/51. | The 100% "best pair" frequency is not a stable directional edge; it is a depth/fee ranking. |
| **Short, non-uniform sample** | 5v run 30 min; total monitor 66 min; 2v/3v/5v segments have different cadence (12–20s). | Not enough for regime conclusions; cross-file comparisons are not apples-to-apples. |
| **Repeated full states in 3v** | 73 unique full pool states out of 76 rows (three repeat rows). | Minor, but confirms some snapshots are not new market states. |

**Good checks:** all 110 five-venue rows have all required fields; all reserves
are finite and positive; all five pair addresses are stable; there are **0
duplicate timestamps**, **0 gaps >60s**, **0 null `best` values**, and **0
recorded RPC errors** (0/550 five-venue reads, 0/962 venue reads across all
files). The zero error rate measures failed calls, not freshness.

## 5. Three next research branches, ranked by evidence

All three are **paper-only**. No wallet keys, signing, live orders, or capital.

### Branch 1 — Stop tuning v2 WBNB/USDT size/gas; test a lower-fee or different market

**Evidence strength: strongest.** 0/110 profitable; gross negative in every
snapshot; zero gas still -$0.2124; no size helps; the widest raw basis is
29.70 bps versus the cheapest 40 bps v2 fee; the best actual zero-size after-fee
result is -15.95 bps.

**Hypothesis:** the five-venue v2 WBNB/USDT cross-DEX trade is structurally
fee-dominated at this size. More 0.1 WBNB v2 snapshots will keep producing the
same negative result.

**Paper-only test:** extend the quote layer to a low-fee Pancake v3 tier (e.g.,
5 bps, if available) with tick crossing, and/or a stablecoin triangle or CEX–DEX
comparison; use block-pinned reserves and a fork simulation with actual
router/gas/slippage. Pre-register a minimum net threshold and collect at least
24 hours of snapshots. No live orders.

**Falsification:** a block-pinned quote with positive net after fees, gas,
slippage and a realistic safety buffer. If none appears after the pre-registered
window, close the v2 WBNB/USDT branch.

### Branch 2 — Fix the paper-book accounting/labeling, then run a true forward paper test

**Evidence strength: strong, direct file evidence.** The 76-trade replay is
-24.67% all-in, PF 0.49, max DD 27.4%; `paper_forward` has 0 trades; stored PnL
omits $319.55 of entry fees; all exits are labeled trailing because the hard
label is unreachable; FIGHT is the only positive symbol but its median is
negative.

**Hypothesis:** the current book cannot tell us whether the trailing strategy has
forward edge. A clean, cost-complete forward paper run is the gating experiment.

**Paper-only test:** record `entry_fee`, `equity_before`, `notional`, and a true
`exit_reason` in the book; replay from a fixed start; then run
`paper-monitor` for 30 days on a pre-registered universe (AGT/RIVER/FIGHT or a
broader safe list). Pre-register minimum trades, PF, median PnL, and max DD. No
live orders.

**Falsification:** forward sample with PF ≤ 1 or negative median after costs over
at least 30 trades. If FIGHT is the only positive contributor again, treat it as
concentration, not edge.

### Branch 3 — Block-pin multi-venue snapshots and audit stale reserves

**Evidence strength: moderate.** BiSwap has only 32 unique reserve states in 110
five-venue snapshots; Bakery 7; the 3v run has a 70-snapshot BiSwap freeze and a
71-snapshot MDEX freeze. No block numbers are stored, so low activity and cached
reads cannot be separated.

**Hypothesis:** some of the measured cross-venue spread is stale-data noise, and
block-pinned snapshots will change the pair ranking or the best net.

**Paper-only test:** fetch all venues at the same block via multicall/archive,
store block number and timestamp per venue, reject snapshots older than a fixed
block age, and rerun the five-venue scan for 24 hours. Compare best-pair
frequency, max net, and the number of near-miss snapshots. No live orders.

**Falsification:** after staleness filtering, the best pair and max net are
materially unchanged and still negative. Then staleness is not the explanation,
and Branch 1 becomes the only monitor branch worth pursuing.

**Do not branch on FIGHT alone yet.** Twenty trades, a negative median, and a
positive total driven by a few winners are not enough evidence; that is a
concentration hypothesis, not a validated edge.

## 6. Commands used

Environment: Python 3.11.9 (plain stdlib; pandas 3.0.5 is installed but not
required). The commands below assume you are in `web3/` (the directory containing
`data/`). The monitor analysis used temporary scripts under `%TEMP%`; the core
reproducible logic is below.

```powershell
python --version

# Headline monitor numbers
python -c "import json,statistics; rows=[json.loads(l) for l in open('data/bsc_monitor_5v_20261201.jsonl',encoding='utf-8')]; nets=[r['best']['net_profit_usd'] for r in rows]; print('n',len(rows),'profitable',sum(n>0 for n in nets)); print('min/median/max',min(nets),statistics.median(nets),max(nets)); print('errors',sum(bool(r['errors']) for r in rows))"

# Paper book all-in reconciliation
python -c "import json,statistics; b=json.load(open('data/paper_book.json',encoding='utf-8')); tr=b['trades']; net=[t['pnl']-t['qty']*t['entry']*0.005 for t in tr]; print('trades',len(tr),'wins',sum(x>0 for x in net),'win_rate',sum(x>0 for x in net)/len(net)); print('avg/median/total',statistics.mean(net),statistics.median(net),sum(net)); print('final_equity',b['equity'])"
```

Pair rescan and drawdown logic:

```python
import json, statistics
from collections import Counter

def quote(r_in, r_out, x, fee_bps):
    fee = fee_bps / 10_000
    xf = x * (1 - fee)
    return r_out * xf / (r_in + xf)

rows = [json.loads(l) for l in open("data/bsc_monitor_5v_20261201.jsonl", encoding="utf-8")]
nets = [r["best"]["net_profit_usd"] for r in rows]
print("snapshots", len(rows), "profitable", sum(n > 0 for n in nets))
print("min/median/max", min(nets), statistics.median(nets), max(nets))
print("rpc_errors", sum(bool(r["errors"]) for r in rows))

best, worst = Counter(), Counter()
for r in rows:
    pools = r["pools"]
    names = sorted(pools)
    scans = {}
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            candidates = []
            for buy, sell in ((a, b), (b, a)):
                mid = quote(pools[buy]["reserve0"], pools[buy]["reserve1"],
                            0.1, pools[buy]["fee_bps"])
                out = quote(pools[sell]["reserve1"], pools[sell]["reserve0"],
                            mid, pools[sell]["fee_bps"])
                candidates.append((out - 0.1) * 560 - 0.09)
            scans[f"{a}/{b}"] = max(candidates)
    best[max(scans, key=scans.get)] += 1
    worst[min(scans, key=scans.get)] += 1
print("best_pair_freq", best)
print("worst_pair_freq", worst)

book = json.load(open("data/paper_book.json", encoding="utf-8"))
trades = sorted(book["trades"], key=lambda t: (t["exit_ts"], t["entry_ts"]))
pnl = [t["pnl"] - t["qty"] * t["entry"] * 0.005 for t in trades]
eq = 10_000.0
peak = eq
mdd = mdd_pct = 0.0
for t, x in zip(trades, pnl):
    eq += x
    peak = max(peak, eq)
    if peak - eq > mdd:
        mdd = peak - eq
        mdd_pct = mdd / peak * 100
print("paper", len(trades), "wins", sum(x > 0 for x in pnl),
      "win_rate", sum(x > 0 for x in pnl) / len(pnl))
print("paper avg/median/total", statistics.mean(pnl),
      statistics.median(pnl), sum(pnl))
print("paper final/mdd", eq, mdd, mdd_pct)
print("exit_reasons", Counter(t["reason"] for t in trades))
```

The full pair table used the same `quote()` function at 0.1 WBNB for every
unordered pair; the size table used the same function at 0.001, 0.01, 0.05, 0.1,
0.5, 1, 5, and 10 WBNB. The zero-size bound used
`(1 - fee_a) * (1 - fee_b) * (spot_b / spot_a) - 1` over every pair and both
directions, then took the maximum.

---

*Read-only research note. No code was modified, no keys were used, and no orders
were placed or signed. Inference from stored snapshots is not a guarantee that a
live trade would fill at those prices.*
