# Web3 / DEX research arm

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
- **Multi-split validation**: repeats the trailing test at 0.5/0.6/0.7/0.8 splits
  and requires positive folds plus enough trades.
- **Triangular scanner**: WBNB/USDT/BUSD cycles within one DEX and across
  Pancake/BiSwap/MDEX.
- **Router quote**: on-chain `getAmountsOut` validation against our pool math.
- **CLI**: `quote-v2`, `quote-v3`, `arb-v2`, `fetch-pool`, `scan-bsc`,
  `monitor-bsc`, `scan-triangle-bsc`, `scan-triangle-multi-bsc`,
  `router-quote`, `trending-bsc`, `backtest-trailing`, `quote-jupiter`,
  `security`.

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

Latest checks:

```text
web3/tests: 37 passed
BSC trending trailing scan (10 pools, last 30%, 50 bps fees):
  RIVER safe: 2 trades, +12.48%, PF 12.54, DD 1.19%
  FIGHT safe: 3 trades, +26.97%, PF 45.52, DD 0.71%
  ARIA safe: 2 trades, -0.27%
  JCT/COAI proxy, EVAA/LIGHT/BASED/PIEVERSE mintable -> rejected
Multi-split validation (0.5/0.6/0.7/0.8):
  RIVER hourly: 4/4 positive, 9 trades, median +11.92%, worst DD 2.17%
  FIGHT hourly: 4/4 positive, 13 trades, median +26.66%, worst DD 1.84%
  RIVER daily: 0 positive, 0 trades; FIGHT daily: 0 positive, 12 trades,
  median -2.46% -> timeframe-dependent.
Non-overlapping walk-forward (250-bar windows):
  RIVER: 1 positive window, 6 trades, median -1.06% -> fail
  FIGHT: 2 positive windows, 10 trades, median -0.37% -> fail
  Both paper candidates are rejected for live; no robust edge yet.
3-page history (~3000 hourly candles) walk-forward:
  RIVER: 2 positive windows, 19 trades, median -1.01% -> fail
  FIGHT: 5 positive windows, 23 trades, median -0.10% -> fail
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
