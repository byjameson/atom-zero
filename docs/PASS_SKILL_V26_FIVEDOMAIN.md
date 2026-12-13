# Pass: v29 fifth domain (Fibonacci) on the five-domain adapter

Status: **passed 2026-12-13.** The passing four-domain adapter was extended
with a fifth independent domain (`fib`). One adapter proposed all five tools on
their **first attempts**; fresh holdout19/20/21/22/23 reuse, the five-domain
gate, staging promotion, package sync and the final product gate all passed.
This is still narrow, adapter-assisted tool synthesis, not autonomous
discovery, general tool synthesis or ASI/RSI. 4.12.0 remains the public release.

## Results

| step | value |
|---|---|
| five-domain adapter | `tmp/fivedomain_adapter_v26/adapter`, bundle SHA `21d65535...` |
| train mix | 750 rows (300 Fibonacci + 75 time + 75 date + 75 GCD + 75 Collatz + 150 small), SHA `39156c85...` |
| Fibonacci discovery baseline | strict **2/20**, lenient **2/20** |
| holdout19 (time) | 100 rows, SHA `64f7c5b5...` |
| holdout20 (date) | 100 rows, SHA `faf3cb7a...` |
| holdout21 (GCD) | 100 rows, SHA `50898907...` |
| holdout22 (Collatz) | 100 rows, SHA `94e330e3...` |
| holdout23 (Fibonacci) | 100 rows, SHA `8faf8c7f...` |
| proposals | **1 attempt each** |
| public / validation | **6/6**, **6/6** per domain |
| hidden tests | **28/28** per domain |
| holdout19/20/21/22/23 reuse | **100/100** each |
| five-domain gate | **`all_passed: true`** |
| staging promotion + sync + product gate | **exit 0** |
| final product gate | **`all_passed: true`**, stage/v6 required |
| product 17/19 (time) | **100/100** / **100/100** routed |
| product 18/20 (date) | **100/100** / **100/100** routed |
| product 21 (GCD) | **100/100** routed |
| product 22 (Collatz) | **100/100** routed |
| product 23 (Fibonacci) | **100/100** routed |
| chat holdout14 over-routing | **0/40** |
| v25 exact skills | arithmetic **100/100**, date **100/100**, 0 wrong parses |
| v25 probes / router matrix | **10/10 `None`**, **29/29** |
| full suite | **2692 passed** |

The Fibonacci public/validation/hidden sets are disjoint from holdout23 and
discovery, hidden is disjoint from public/validation, and one hidden case is
F(350) to exercise the unbounded route. `fib` was accepted on the first attempt.

## Accepted Fibonacci code

```python
def fib(n: int) -> int:
    memo = {0: 0, 1: 1}
    def _fib(k):
        if k not in memo:
            memo[k] = _fib(k - 1) + _fib(k - 2)
        return memo[k]
    return _fib(n)
```

The other four accepted tools are unchanged from the four-domain stage except
where the adapter proposed a new correct variant (time now uses `%02d:%02d`
formatting; date uses a one-line `weekday()` return). All were re-tested at
gate time.

## Registry and product state

- `time_add_minutes` — canonical **v6**, stage `five-domain-adapter`, code SHA
  `f97bfab9...`.
- `date_weekday` — canonical **v6**, stage `five-domain-adapter`, code SHA
  `1ee9ff1c...`.
- `gcd_integer` — canonical **v6**, stage `five-domain-adapter`, code SHA
  `998e42bd...`.
- `collatz_integer` — canonical **v6**, stage `five-domain-adapter`, code SHA
  `d774cbbf...`.
- `fibonacci_integer` — canonical **v6**, stage `five-domain-adapter`, code SHA
  `1caa106d...`.
- Previous v5 entries are archived as `*_fourdomain.json`; older generations
  (`*_threedomain`, `*_multitool`, `*_tool_adapter`, teacher/rejected) remain as
  history.
- `src/atomzero/accepted_tools.json` bundles all five v6 tools; the product
  route supports time, date, GCD, Collatz and Fibonacci prompt families.
- Real `/v1/agent/chat` endpoint tests pass for all five tools; holdout17–23
  route 100/100.

## Safety controls used

- Promotion was validated in a **staging registry/package** first; only a
  passing staging product gate was committed to the real product state.
- The final product gate ran through `final_fivedomain_product_gate.py` with
  `--require-stage five-domain-adapter --require-version 6`; failure would have
  triggered rollback.
- Gate and promotion are bound to the current loop hash, all seven holdout
  hashes, discovery hashes, train-mix hash and adapter bundle hash.
- The gate checks train-mix composition (750 rows, exact source counts), rejects
  holdout23/discovery value leakage and Fibonacci hidden-holdout overlap.

## Training

- Base `byjameson/atom-zero-1.5b`, initialized from and KL-regularized to the
  passing four-domain adapter; 500 steps, rank 32/alpha 64, lr 4e-5, KL beta
  0.2, seed 52, 4-bit.
- Final loss 0.022; 482,453 tokens.
- Adapter bundle SHA-256:
  `21d6553587463f964c3e32c7f5b149b9663e52ce25665cfa0da11d1bf32ab91c`.

## What is proven

- One adapter carries **five** tools and proposes each from its own prompt.
- All five proposals were accepted on the first attempt; hidden tests, fresh
  holdout19–23 reuse, gate-time sandbox re-run, locale check, v25
  non-regression, staging promotion and final product routing passed.
- The canonical product tools are the five-domain adapter's accepted code;
  previous generations are archived rather than lost.

## What is not proven

- The adapter was trained on curated tool-proposal data; it did not discover the
  need, choose the domains or invent the algorithms.
- Five narrow domains are not general tool synthesis. No sixth domain yet.
- Chat holdout14 was checked for over-routing only; it was not re-scored with
  the model for this branch. No release gate is claimed.
- 4.12.0 remains the public release; this branch did not publish a new version.

## Next branch

A sixth independent domain is one option; the other is a release-gated Atom
Zero product integration that turns the five accepted tools into a shipped
capability with the existing 4.12.0 chat/safety gate. Only after a release gate
or multi-domain retention across a fresh sixth domain should the claim broaden.

## Evidence

- `research/results/skill_v26_fivedomain_loop.json`
- `research/results/skill_v26_fivedomain_gate.json`
- `research/results/product_route_gate_fivedomain_staging.json`
- `research/results/product_route_gate_fivedomain_final.json`
- `data/tool_registry/` canonical v6 entries and archives
- `data/tool_registry_fivedomain/` scratch entries
- `data/skills_v26/holdout23.jsonl`, `fibonacci_discovery.jsonl`,
  `fivedomain_holdouts_manifest.json`
- `data/tool_adapter_v26_fivedomain/train_mix.jsonl`
- `docs/PREREG_SKILL_V26_FIVEDOMAIN.md`
- `research/tool_loop_v26_fivedomain.py`,
  `research/skill_v26_fivedomain_gate.py`,
  `research/promote_fivedomain.py`,
  `research/final_fivedomain_product_gate.py`
