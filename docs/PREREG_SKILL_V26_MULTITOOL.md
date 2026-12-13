# Pre-registration: v26 single multi-tool adapter (time + date)

**Result: PASSED** — see `docs/PASS_SKILL_V26_MULTITOOL.md`.

Frozen before the multi-tool adapter proposal loop and gate. No holdout19/20
result was inspected before this file; both splits are excluded from training.

## Question

Can one adapter carry both accepted tools and propose each of them from its own
prompt, then pass fresh reuse and product-regression gates without losing the
earlier domains?

## Frozen data

| item | value |
|---|---|
| holdout19 (time) | `data/skills_v26/holdout19.jsonl`, 100 rows, SHA `64f7c5b5...` |
| holdout20 (date) | `data/skills_v26/holdout20.jsonl`, 100 rows, SHA `faf3cb7a...` |
| multi-tool train mix | `data/tool_adapter_v26_multitool/train_mix.jsonl`, 750 rows, SHA `959b0b80...` |
| hidden tests | 28 time + 28 date cases |

The mix is 300 time + 300 date + 150 small-function examples. It excludes
holdout19/20 prompts, holdout19 time examples and holdout20 date examples.
Existing holdout17/18 remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter (`tmp/multitool_adapter_v26/adapter`) proposes both
   `add_minutes` and `weekday_of` from separate prompts.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `multi_time_add_minutes` and `multi_date_weekday`
   are **accepted**, stage `multi-tool-adapter`, code hashes match the accepted
   attempts, and both codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19 **100/100**, holdout20 **100/100**.
5. Data integrity: holdout19/20 file hashes and row counts match their
   manifests; provenance hashes match.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17 **100/100**, holdout18 **100/100** through the actual
   router with the multi-tool code.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, both tools are promoted into the canonical registry and packaged
    product route; `product_route_gate.py` passes and the full test suite
    passes.

Any failure rejects the multi-tool stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init/KL ref s23; 700 steps, rank 32/alpha 64,
lr 4e-5, KL beta 0.2, seed 36, 4-bit. The adapter SHA is recorded in the loop
and registry and must match between them; it is not a performance criterion.
