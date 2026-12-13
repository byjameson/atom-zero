# Pre-registration: v29 fifth domain (Fibonacci) on the four-domain adapter

**Result: PASSED** — see `docs/PASS_SKILL_V26_FIVEDOMAIN.md`.

Frozen before the five-domain adapter proposal loop and gate. No holdout23
result was inspected before this file; holdout23 and Fibonacci discovery are
excluded from training.

## Question

Can the existing four-domain adapter add a fifth, independent tool (Fibonacci
F(n)) while retaining `add_minutes`, `weekday_of`, `gcd` and `collatz_steps`,
and pass fresh reuse plus product regression gates?

## Frozen data

| item | value |
|---|---|
| Fibonacci discovery | `data/skills_v26/fibonacci_discovery.jsonl`, 20 rows, SHA `04d2402a...` |
| holdout23 | `data/skills_v26/holdout23.jsonl`, 100 rows, SHA `8faf8c7f...` |
| fifth-domain train mix | `data/tool_adapter_v26_fivedomain/train_mix.jsonl`, 750 rows, SHA `39156c85...` |
| hidden tests | 28 time + 28 date + 28 GCD + 28 Collatz + 28 Fibonacci |

The mix is 300 Fibonacci + 75 time + 75 date + 75 GCD + 75 Collatz + 150 small
functions. Holdout23/Fibonacci discovery prompts and values are excluded.
Existing holdout17–22 remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing four-domain adapter proposes
   `fib`, and still proposes `add_minutes`, `weekday_of`, `gcd` and
   `collatz_steps`.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `quint_time_add_minutes`, `quint_date_weekday`,
   `quint_gcd_integer`, `quint_collatz_steps`, `quint_fibonacci_integer` are
   **accepted**, stage `five-domain-adapter`, code hashes match the accepted
   attempts, and all codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19/20/21/22/23 **100/100** each.
5. Data integrity: holdout23/discovery hashes and rows, train-mix hash and
   adapter bundle hash are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17–22 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all five tools are promoted into the canonical registry and
    packaged product route; `product_route_gate.py` with the required stage and
    version passes and the full test suite passes.

Any failure rejects the fifth-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/fourdomain_adapter_v26/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5,
KL beta 0.2, seed 52, 4-bit. The adapter bundle SHA covers weights and config
and must match between the loop, registry and gate.
