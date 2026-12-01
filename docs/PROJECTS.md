# Project dashboard

Date: 2026-12-01 16:55 local

Three active arms. They share the rule: **no live money without a gate**, and
no new Vast spend on the Atom Zero line until the current credit/result is
clear.

## 1. Atom Zero (main model)

- **v4 300M training:** step **25,576 / 45,776** (55.9%), ~41,146 tok/s,
  ETA **~4.5 h**. Vast instance **63468137**; credit **$8.50**.
- `run_v4_pipeline.py` is waiting for the checkpoint. On arrival it runs
  `finalize_v4` → SFT mix A → `gate_candidate`.
- **Corpus v6:** 3.315B / 6B tokens; build continues. HF upload is paused until
  after the v4 checkpoint download.
- No 3.8.0 checkpoint or release exists yet. Release bar:
  `docs/RELEASE_3.8_CRITERIA.md`.
- 3.7.0 remains the released model (copy 69.0, multi both 86.5, drift 30.5).
- Budget policy: `docs/BUDGET.md`. v6 training (~$27.5) is deferred until
  sponsor credit.
- Tests: root VM **1880 passed / 20/20** (last full run).

## 2. Streamft (separate product)

- Released **1.0.5**; PyPI, GitHub, dev.to/X/LinkedIn posts done.
- No active development this turn; it is stable.
- Keep it as a separate folder/repo arm; a new version needs its own dev.to
  article.

## 3. Quant / Web3 (separate research)

### Binance quant

- `quant/` has Binance USDT-margined data, cost-aware backtest, 1% equity
  risk/target + time stop, walk-forward gate, dry-run broker and guarded
  testnet adapter.
- **31 tests passed** locally and on the VM.
- 90-day 5m/15m and 365-day 1h walk-forwards: **all failed the gate**; no paper
  candidate. Filtered breakout improved BTC 1h but still lost; funding overlay
  and 2:1 target also failed. Evidence: `quant/results/SUMMARY.md`.
- Decision needed: next edge family (funding/basis carry, order-flow, or relax
  the 1% rule). Do not tune the same 90-day window further.

### Web3 read-only

- `web3/` has Uniswap v2/v3 quotes, cross-DEX v2 arbitrage scanner, gas model,
  token allowlist, BSC PancakeSwap/BiSwap RPC connector and a Solana Jupiter
  quote.
- **17 tests passed** locally and on the VM.
- Live BSC snapshot: WBNB/USDT reserves 13,372 WBNB / 7,502,248 USDT; 1 WBNB
  quote ~559.6 USDT. Pancake/BiSwap best arb snapshot **-$0.249** at 0.1 WBNB
  (gas $0.09) → no arb at that moment.
- Live Solana Jupiter quote: 1 SOL -> ~73.22 USDC.
- **No wallet keys, no signing, no live orders.**
- Next: BSC continuous pool/swap monitoring and multi-venue scan; Solana
  Raydium/Orca account adapter only after a real quote-edge test.

## Cross-project rules

1. Atom Zero model releases require the full gate and VM evidence.
2. Quant/web3 never gets live funds without paper + small-live + kill switch.
3. Vast is only for jobs the host cannot run; one Atom Zero instance at a time.
4. Every new 0.1 release gets new posts, profile updates and a sponsor update.
5. Keep negative results; they are part of the registry.
