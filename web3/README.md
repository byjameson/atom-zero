# Web3 / DEX research arm

**PAUSED 2026-12-01.** No collectors, monitors or price loops are running. The
code and negative results are kept as a research archive; do not add new
strategies unless the user reopens it.

Read-only on-chain research primitives. **No wallet keys, no signing, no live
orders.** This is a separate arm from Atom Zero, Streamft and the Binance quant
arm.

## Why read-only first

On-chain “more movement” is not automatically more edge. The hard parts are gas,
slippage, MEV/leading bots, failed transactions, honeypots, rug pulls, token
approvals and fragmented liquidity. A quote simulator is the first honest step:
measure whether a spread survives **after** costs.

## What is implemented

- **Uniswap-v2 exact-input quote**: constant product, fee, spot/execution price,
  price impact.
- **Uniswap-v3 single-range quote**: liquidity + sqrt-price approximation;
  does **not** cross initialized ticks yet.
- **Cross-DEX v2 arbitrage scanner**: scans buy-on-A/sell-on-B and the reverse,
  includes gas in USD.
- **Gas model**: gas units × (base + priority) × native USD.
- **Risk allowlist**: allowed tokens, max trade USD, max slippage, min liquidity.
- **Paper execution gate**: only positive net opportunities with safe tokens
  update a simulated account; no signing.
- **Token safety**: read-only GoPlus honeypot/tax/holder checks.
- **Trending screener**: GeckoTerminal BSC pools filtered by liquidity, volume,
  age and volatility, with GoPlus checks.
- **Trailing-stop backtest**: long-only breakout; no fixed profit cap, exits on
  a trailing/hard stop (fees and slippage included).
- **Trending token scan**: filters safe, liquid, high-volume BSC pools and runs
  the trailing backtest on each.
- **New-pool discovery**: GeckoTerminal BSC pools created in the last 48h,
  screened with lower age/liquidity thresholds for earlier discovery.
- **Sub-minute trade collector**: reads BSC V2 `Swap`, PancakeSwap V3 `Swap`
  and PancakeSwap Infinity CL `Swap` logs through JSON-RPC and builds
  10-second (or 1-second) bars. GeckoTerminal's `second` timeframe is paid-only,
  so on-chain logs are the free path.
- **Trade-level backtest**: `collect-trades`, `trade-bars` and `trade-backtest`
  run the same trailing logic on sub-minute bars instead of hourly candles.
- **10s forward loop**: `dexresearch.trade_loop` keeps a watchlist, collects
  swaps every 10s, validates 30-minute windows every 5 minutes, updates the
  registry and feeds the paper allocator.
- **Entry modes**: breakout (default), momentum and mean-reversion entries share
  the same trailing/hard-stop exit; no fixed profit cap.
- **Cross-venue spread**: compares the same token on two pools at the same
  timestamps and nets out fees and slippage before calling it an opportunity.
- **Adaptive out-of-sample validation**: each fold picks the best grid cell on
  a training window and applies it to the next disjoint test window, so the
  selection process is tested, not just the best in-sample cell.
- **Persistent paper book**: forward-only JSON state; processes only new candles
  and never touches a wallet.
- **Portfolio allocator**: ranks validated paper candidates by a risk-adjusted
  walk-forward score and assigns per-pool target weights with max-position and
  max-gross caps, so capital is not tied to a single token.
- **Research loop**: scans trending durations, retries safe watch candidates,
  runs non-overlapping walk-forward, keeps a candidate registry and updates the
  forward paper book from it (`research-loop`, `paper-monitor`).
- **Multi-split validation**: repeats the trailing test at 0.5/0.6/0.7/0.8 splits
  and requires positive folds plus enough trades.
- **Triangular scanner**: WBNB/USDT/BUSD cycles within one DEX and across
  Pancake/BiSwap/MDEX.
- **Router quote**: on-chain `getAmountsOut` validation against our pool math.
- **CLI**: `quote-v2`, `quote-v3`, `arb-v2`, `fetch-pool`, `scan-bsc`,
  `monitor-bsc`, `scan-triangle-bsc`, `scan-triangle-multi-bsc`,
  `router-quote`, `trending-bsc`, `backtest-trailing`, `quote-jupiter`,
  `security`, `paper-update`, `paper-monitor`, `research-loop`,
  `collect-trades`, `trade-bars`, `trade-backtest`, `adaptive-trades`,
  `cross-venue-spread`.

## Profit policy

There is **no fixed profit cap** in this arm. The research exit is a trailing
stop (plus a hard stop for tail risk), so winners are allowed to run; upside is
not capped. Risk is bounded by position size and the hard stop, not by a small
take-profit.

## Quickstart

```powershell
cd web3
PYTHONPATH=. python -m pytest tests -q
PYTHONPATH=. python -m dexresearch.cli quote-v2 `
  --token0 WETH --token1 USDC --reserve0 1000000 --reserve1 2000000 `
  --token-in WETH --amount-in 1000
PYTHONPATH=. python -m dexresearch.cli arb-v2 `
  --token0 WETH --token1 USDC --a0 1000000 --a1 2000000 `
  --b0 1000000 --b1 2100000 --token-in WETH --max-input 1000
PYTHONPATH=. python -m dexresearch.cli scan-bsc --max-input 10
PYTHONPATH=. python -m dexresearch.cli monitor-bsc `
  --iterations 120 --interval 10 --out data/bsc_monitor.jsonl
```

`monitor-bsc` polls the read-only pools and appends one JSON line per snapshot.
It is data collection, not an execution bot.

The research loop is the forward paper loop:

```powershell
# one pass: scan, security, trailing, non-overlap, registry
PYTHONPATH=. python -m dexresearch.cli research-loop --duration 24h --top 10
# keep scanning every 30 minutes with rotating durations
PYTHONPATH=. python -m dexresearch.loop --iterations -1 --interval 1800
# only update paper candidates / open positions from the registry
PYTHONPATH=. python -m dexresearch.cli paper-monitor
# rank validated candidates and apply target weights, then update
PYTHONPATH=. python -m dexresearch.cli paper-monitor --allocate \
  --max-positions 3 --per-position 0.2 --max-gross 0.6
```

A candidate becomes `paper` only after the non-overlapping walk-forward passes.
`watch` means the safety screen passed but OHLCV/validation was unavailable; it
is retried on later runs. The allocator only chooses among `paper` candidates
and never resizes an already-open paper position. No candidate is ever sent to a
wallet.

The 10-second forward loop uses the watchlist:

```powershell
# 4-pool watchlist: FIGHT/RIVER Infinity + IDOL V3 + WBNB/USDT V2
PYTHONPATH=. python -m dexresearch.trade_loop --minutes 0
```

It writes `research/registry_10s.json`, `data/paper_10s.json` and
`research/trade_loop_status.json`; every pool is read-only on-chain data.

Latest checks:

```text
web3/tests: 87 passed locally and on the VM
10s forward loop (4 pools: FIGHT/RIVER Infinity, IDOL V3, WBNB/USDT V2):
  1,000-block backfill: FIGHT 904 swaps, RIVER 545, WBNB/USDT 191; 0 errors
  46 x 10s bars per pool after the first minutes; status `collecting` until
  the 90-bar / 15-minute walk-forward window is available
  every 5 minutes: 10s walk-forward (90-bar window, 45-bar step) -> registry
  -> paper/allocator
  first full validation: all 4 rejected. WBNB -1.07%, RIVER -0.20%,
  FIGHT -0.97%, IDOL -0.19% median return; 3 windows each; 0 paper.
  adaptive out-of-sample (train 60 bars, test 30, 30-bar step):
  FIGHT 1/6 positive, median -0.025; RIVER 1/6, -0.169; IDOL 1/5, -0.007;
  WBNB 0/6, -0.164 -> all failed; no paper.
Cross-venue RIVER (Infinity 0.007% vs Pancake V3 0.25%):
  44 common 10s bars, mean spread 0.73 bps, median 1.01 bps, max 43.1 bps;
  costs 50 bps -> net -23.31 bps at the best print; not passed.
Sub-minute trade collector (BSC on-chain Swap logs, JSON-RPC):
  WBNB/USDT V2: 211 swaps -> 46 bars at 10s
  ARK/USDT V2: 355 swaps -> 46 bars at 10s
  ONE/WBNB V2 (new pool): 2,110 swaps in ~150s -> 16 bars at 10s
  FIGHT/USDT Infinity CL: 46 bars at 10s; scan integration reports
    `bar_source=onchain-infinity`
  10s ARK backtest sample: 5 trades, -0.99% (50 bps costs)
  FIGHT 10s sample with 7 bps fee / 10 bps slippage: 3 trades, -0.13%
  GeckoTerminal `second` timeframe is paid-only; on-chain V2 and Infinity
  CL logs are the free path. Other V3 pools fall back to public 1m bars.
BSC trending trailing scan (10 pools, 2 pages, 1h duration):
  AGT safe: 8 trades, +2.96%, PF 1.49, DD 5.65% -> initial pass
  FIGHT safe: 6 trades, +22.67%, PF 7.01, DD 4.07% -> initial pass
  HANA safe: 2 trades, +4.97% -> fails min trade count
  RIVER safe: 2 trades, +12.48%
  ARIA safe: 7 trades, -0.19%
  JCT/COAI/NVDAB proxy, EVAA/LIGHT mintable -> rejected
Non-overlapping walk-forward (250-bar, 3 pages):
  AGT: 2 positive windows, 33 trades, median -1.24% -> fail
  RIVER: 2 positive, 19 trades, median -1.01% -> fail
  FIGHT: 5 positive, 23 trades, median -0.10% -> fail
Entry-mode branch (24h trending, 2 pages):
  momentum: FIGHT 10 trades +25.54%, RIVER 7 trades +7.25% -> initial passes
  FIGHT momentum walk-forward: 6/12 positive, median -0.005%, mean +2.13%,
    but the mean is driven by one +29.29% window -> still fail
  RIVER momentum: 3 positive, median -1.69% -> fail
  mean_reversion: FIGHT 5 trades +27.08%; walk-forward 3 positive,
    median -0.055% -> fail
New-pool discovery (20 rows, 1 page, screened):
  2 candidates, both rejected by GoPlus (few_holders); no paper candidate
Persistent paper book (AGT/RIVER/FIGHT, 3 pages, 50 bps):
  historical replay: 10k -> 7,533, 76 trades -> negative
  forward state initialized: 10k, flat, last_ts at latest candle
BSC 5-venue monitor: 110 snapshots, 0 profitable, best -$0.3024,
  0 RPC errors.
BSC trending screener (live, 20 pools):
  5 pass liquidity/volume/age filters
  RIVER, ARIA, AKE: no GoPlus risk flags
  JCT: proxy_contract; EVAA: mintable
BSC PancakeSwap WBNB/USDT pair (live RPC):
  pair 0x16b9a82891338f9ba80e2d6970fdda79d1eb0dae
  reserves 13,372 WBNB / 7,502,248 USDT
  1 WBNB quote -> 559.59 USDT, fee 25 bps
BSC router quote (live getAmountsOut):
  1 WBNB -> 559.415 USDT (matches pool math)
BSC triangular WBNB/USDT/BUSD (live):
  single-DEX best net -$0.447; multi-venue best -$0.466; no cycle after gas
BSC token safety (live GoPlus):
  WBNB: no honeypot, 0% tax, 9,024,160 holders, no risk reasons
BSC Pancake/BiSwap/MDEX/ApeSwap/BakerySwap scan (10 WBNB max, live):
  best net -$0.334 at 0.1 WBNB; gas $0.09
  no profitable snapshot at that moment
BSC 3-venue monitor, first 76 snapshots:
  0 profitable; best net -$0.3209; 0 RPC errors
Solana Jupiter quote (live, read-only):
  1 SOL -> ~73.22 USDC, route BisonFi/Phoenix
v2 quote 1000 WETH at 1,000,000/2,000,000 reserves:
  amount_out 1992.014, fee 3.0, impact 0.399%
```

The BSC connector is read-only: `eth_call` to the PancakeSwap/BiSwap
factories and pairs, `getReserves()` and `getPair()`. No keys, no signing.
Reserves are normalized by `decimals0`/`decimals1`; pass them for non-18-decimal
tokens. A single snapshot with no arb does **not** prove arb never exists; it
only says this snapshot was not profitable after fees/gas.

Raw reserves are used directly; the quote assumes token_in and token_out share
the same decimals. Normalize decimals before quoting mixed-decimal tokens.

## BNB Chain vs Solana

**BSC first** because PancakeSwap v2/v3 is Uniswap-compatible: the existing
constant-product and concentrated-liquidity math applies, MetaMask/EVM tooling
works, gas is cheap, and the live read-only pool fetch is already verified.

**Solana** is a separate stack: transactions, compute units, priority fees,
blockhash expiry, Jito bundles, Jupiter routing, Raydium/Orca/Meteora account
layouts. A **read-only Jupiter quote** is implemented and verified; full
Raydium/Orca account parsing and execution are not. Do not pretend the EVM code
covers that.

## What this is not

- Not a live trading bot.
- Not MetaMask automation.
- Not a full Uniswap-v3 tick map or router.
- Not a backtest of historical pool states (no data ingestion yet).
- Not evidence of a profitable edge.

## Safety rules for any future live layer

1. Dedicated hot wallet with only risk capital; never the main wallet.
2. Token allowlist; no arbitrary token approvals.
3. Transaction simulation (`eth_call`/fork) before signing.
4. Max spend per trade/day; slippage cap; kill switch.
5. Testnet and mainnet-fork paper trading before tiny live size.
6. Private RPC/relay to reduce sandwich/MEV exposure; never build predatory
   sandwich bots.
7. Revoke approvals; monitor nonce/gas; handle failed transactions.

## Next

- Real pool snapshots via RPC/indexer (Base/Arbitrum first, not Ethereum mainnet
  for small trades).
- Fork simulation (Anvil/Hardhat) with actual router calls.
- Historical swap/fee/gas replay; compare quoted vs realized slippage.
- Only then decide whether a specific DEX/Cex or cross-DEX inefficiency is real.

This is engineering research, **not financial advice**.
