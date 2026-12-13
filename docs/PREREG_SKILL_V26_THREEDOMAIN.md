# Pre-registration: v27 third domain (GCD) on the multi-tool adapter

**Result: PASSED** — see `docs/PASS_SKILL_V26_THREEDOMAIN.md`.

Frozen before the three-domain adapter proposal loop and gate. No holdout21
result was inspected before this file; holdout21 and GCD discovery are excluded
from training.

## Question

Can the existing multi-tool adapter add a third, independent tool (GCD) while
retaining `add_minutes` and `weekday_of`, and pass fresh reuse plus product
regression gates?

## Frozen data

| item | value |
|---|---|
| GCD discovery | `data/skills_v26/gcd_discovery.jsonl`, 20 rows, SHA `fc61d143...` |
| holdout21 | `data/skills_v26/holdout21.jsonl`, 100 rows, SHA `50898907...` |
| third-domain train mix | `data/tool_adapter_v26_threedomain/train_mix.jsonl`, 650 rows, SHA `2f20e7be...` |
| hidden tests | 28 time + 28 date + 28 GCD cases |

The mix is 300 GCD + 100 time replay + 100 date replay + 150 small functions.
Holdout21/GCD discovery prompts and pairs are excluded. Existing holdout17–20
remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing multi-tool adapter proposes
   `gcd`, and still proposes `add_minutes` and `weekday_of`.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `tri_time_add_minutes`, `tri_date_weekday`,
   `tri_gcd_integer` are **accepted**, stage `three-domain-adapter`, code hashes
   match the accepted attempts, and all codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19 **100/100**, holdout20 **100/100**, holdout21
   **100/100**.
5. Data integrity: holdout21 hash/rows and provenance hashes match; train-mix
   and adapter file hashes are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17/18/19/20 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all three tools are promoted into the canonical registry and
    packaged product route; `product_route_gate.py` with the required stage and
    version passes and the full test suite passes.

Any failure rejects the third-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/multitool_adapter_v26/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5, KL
beta 0.2, seed 45, 4-bit. The adapter SHA is a bundle hash over
`adapter_model.safetensors` and `adapter_config.json`, recorded in the loop and
registry and matched between them.
