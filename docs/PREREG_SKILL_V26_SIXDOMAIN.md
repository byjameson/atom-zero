# Pre-registration: v30 sixth domain (factorial) on the five-domain adapter

Frozen before the six-domain adapter proposal loop and gate. No holdout24
result was inspected before this file; holdout24 and factorial discovery are
excluded from training.

## Question

Can the existing five-domain adapter add a sixth, independent tool
(`factorial`) while retaining `add_minutes`, `weekday_of`, `gcd`,
`collatz_steps` and `fib`, and pass fresh reuse plus product regression gates?

## Frozen data

| item | value |
|---|---|
| factorial discovery | `data/skills_v26/factorial_discovery.jsonl`, 20 rows, SHA `070e81f4...` |
| holdout24 | `data/skills_v26/holdout24.jsonl`, 100 rows, SHA `c95a624d...` |
| sixth-domain train mix | `data/tool_adapter_v26_sixdomain/train_mix.jsonl`, 750 rows, SHA `b05146c5...` |
| hidden tests | 28 time + 28 date + 28 GCD + 28 Collatz + 28 Fibonacci + 28 factorial |

The mix is 300 factorial + 60 each replay for the five earlier domains + 150
small functions. Holdout24/factorial discovery prompts and values are excluded.
Existing holdout17–23 remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing five-domain adapter proposes
   `factorial`, and still proposes the five earlier tools.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `sext_*` are **accepted**, stage
   `six-domain-adapter`, code hashes match the accepted attempts, and all codes
   pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19/20/21/22/23/24 **100/100** each.
5. Data integrity: holdout24/discovery hashes and rows, train-mix hash,
   composition/leakage and adapter bundle hash are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17–23 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all six tools are promoted into the canonical registry and
   packaged product route; `product_route_gate.py` with the required stage and
   version passes and the full test suite passes.

Any failure rejects the sixth-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/fivedomain_adapter_v26/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5,
KL beta 0.2, seed 56, 4-bit. The adapter bundle SHA covers weights and config
and must match between the loop, registry and gate.
