# Pre-registration: v31 seventh domain (prime counting) on the six-domain adapter

Frozen before the seven-domain proposal loop and gate. No holdout25 result was
inspected before this file. Holdout25, prime discovery and the reserved
public/validation values are excluded from training.

## Question

Can the existing six-domain adapter add a seventh, independent exact tool
(`prime_count`) while retaining `add_minutes`, `weekday_of`, `gcd`,
`collatz_steps`, `fib` and `factorial`, and pass fresh reuse plus product
regression gates?

## Frozen data

| item | value |
|---|---|
| prime discovery | `data/skills_v26/prime_discovery.jsonl`, 20 rows, SHA `2fd41105...` |
| holdout25 | `data/skills_v26/holdout25.jsonl`, 100 rows, SHA `afd1181f...` |
| seven-domain train mix | `data/tool_adapter_v27_sevendomain/train_mix.jsonl`, 810 rows, SHA `814925a6...` |
| hidden tests | 28 time + 28 date + 28 GCD + 28 Collatz + 28 Fibonacci + 28 factorial + 28 prime |

The mix is 300 prime + 60 each replay for the six earlier domains + 150 small
functions. Holdout25/discovery prompts and values plus public/validation values
are excluded from prime training rows. Prime hidden values are drawn from
501–1000 while training and holdouts use 0–500. Existing holdout17–24 remain
regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing six-domain adapter proposes
   `prime_count`, and still proposes the six earlier tools.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `sept_*` are **accepted**, stage
   `seven-domain-adapter`, code hashes match the accepted attempts, and all
   codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19/20/21/22/23/24/25 **100/100** each.
5. Data integrity: holdout25/discovery hashes and rows, train-mix hash,
   composition/leakage and adapter bundle hash are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17–24 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all seven tools are promoted into the canonical registry and
    packaged product route; `product_route_gate.py` with the required stage and
    version passes and the full test suite passes.

Any failure rejects the seventh-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/sixdomain_adapter_v26/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5,
KL beta 0.2, seed 61, 4-bit. The adapter bundle SHA covers weights and config
and must match between the loop, registry and gate.
