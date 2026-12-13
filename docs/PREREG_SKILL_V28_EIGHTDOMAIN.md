# Pre-registration: v32 eighth domain (modular exponentiation) on the seven-domain adapter

Frozen before the eight-domain proposal loop and gate. No holdout26 result was
inspected before this file. Holdout26, modpow discovery and the reserved
public/validation triples are excluded from training.

## Question

Can the existing seven-domain adapter add an eighth, independent exact tool
(`mod_pow`) while retaining the seven earlier tools and pass fresh reuse plus
product regression gates?

## Frozen data

| item | value |
|---|---|
| modpow discovery | `data/skills_v26/modpow_discovery.jsonl`, 20 rows, SHA `5c1088e3...` |
| holdout26 | `data/skills_v26/holdout26.jsonl`, 100 rows, SHA `7c26add1...` |
| eight-domain train mix | `data/tool_adapter_v28_eightdomain/train_mix.jsonl`, 870 rows, SHA `02d6d36d...` |
| hidden tests | 28 time + 28 date + 28 GCD + 28 Collatz + 28 Fibonacci + 28 factorial + 28 prime + 28 modpow |

The mix is 300 modpow + 60 each replay for the seven earlier domains + 150
small functions. Holdout26/discovery prompts and triples plus public/validation
triples are excluded from modpow training rows. Modpow hidden triples use the
separate large range (base 101–999, exponent 1000–5000, modulus 1000–99991).
Existing holdout17–25 remain regression sets, not training data.

## Acceptance criteria (all required)

1. One adapter initialized from the passing seven-domain adapter proposes
   `mod_pow`, and still proposes the seven earlier tools.
2. Each proposal: public 6/6, validation 6/6, hidden **28/28**.
3. Scratch registry entries `oct_*` are **accepted**, stage
   `eight-domain-adapter`, code hashes match the accepted attempts, and all
   codes pass a gate-time sandbox re-run.
4. Fresh reuse: holdout19/20/21/22/23/24/25/26 **100/100** each.
5. Data integrity: holdout26/discovery hashes and rows, train-mix hash,
   composition/leakage and adapter bundle hash are checked.
6. Date code is locale-independent (`tr_TR.UTF-8` probe returns `Sunday`).
7. Regression: holdout17–25 **100/100** through the actual router.
8. v25 non-regression: arithmetic **100/100**, date **100/100**, 0 wrong
   parses, probes **10/10 `None`**, router matrix **29/29**.
9. No over-routing: chat holdout14 **0/40**.
10. On pass, all eight tools are promoted into the canonical registry and
    packaged product route; `product_route_gate.py` with the required stage and
    version passes and the full test suite passes.

Any failure rejects the eighth-domain stage. No release, no autonomous
self-tooling, no ASI/RSI claim.

## Training recipe

Base `byjameson/atom-zero-1.5b`, init **and** KL ref
`tmp/sevendomain_adapter_v27/adapter`; 500 steps, rank 32/alpha 64, lr 4e-5,
KL beta 0.2, seed 65, 4-bit. The adapter bundle SHA covers weights and config
and must match between the loop, registry and gate.
