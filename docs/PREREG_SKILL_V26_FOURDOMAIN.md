# Pre-registration: v28 fourth domain (Collatz) on the three-domain adapter

**Result: PASSED** — see `docs/PASS_SKILL_V26_FOURDOMAIN.md`.

Frozen before the four-domain adapter proposal loop and gate. No holdout22
result was inspected before this file; holdout22 and Collatz discovery are
excluded from training.

## Question

Can the existing three-domain adapter add a fourth, independent tool (Collatz
step count) while retaining `add_minutes`, `weekday_of` and `gcd`, and pass
fresh reuse plus product regression gates?

## Frozen data

| item | value |
|---|---|
| Collatz discovery | `data/skills_v26/collatz_discovery.jsonl`, 20 rows, SHA `ef635801...` |
| holdout22 | `data/skills_v26/holdout22.jsonl`, 100 rows, SHA `94e330e3...` |
| fourth-domain train mix | `data/tool_adapter_v26_fourdomain/train_mix.jsonl`, 750 rows, SHA `dfbaaccd...` |
| hidden tests | 28 time + 28 date + 28 GCD + 28 Collatz |

The mix is 300 Collatz + 100 time replay + 100 date replay + 100 GCD replay +
150 small functions. Holdout22/Collatz discovery prompts and values are
excluded. Existing holdout17–21 remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing three-domain adapter proposes
   `collatz_steps`, and still proposes `add_minutes`, `weekday_of` and `gcd`.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `quad_time_add_minutes`, `quad_date_weekday`,
   `quad_gcd_integer`, `quad_collatz_steps` are **accepted**, stage
   `four-domain-adapter`, code hashes match the accepted attempts, and all
   codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19 **100/100**, holdout20 **100/100**, holdout21
   **100/100**, holdout22 **100/100**.
5. Data integrity: holdout22/discovery hashes and rows, train-mix hash and
   adapter bundle hash are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17–21 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all four tools are promoted into the canonical registry and
    packaged product route; `product_route_gate.py` with the required stage and
    version passes and the full test suite passes.

Any failure rejects the fourth-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/threedomain_adapter_v26/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5,
KL beta 0.2, seed 49, 4-bit. The adapter bundle SHA covers weights and config
and must match between the loop, registry and gate.
