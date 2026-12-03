# 4.2.0 hold — 2026-12-03

**Status: hold lifted 2026-12-03 for the v26 4-path candidate.** The v25
3-path candidate was held. The v26 4-path candidate (v6 base + 4.1.0
identity/content/echo) met the pre-specified **2-of-3** seed rule: seed 29
(100 / 91.4 / 95.7 / 20.15) and seed 17 (100 / 91.1 / 95.55 / 20.15) pass.
Seed 29 is selected; its product gate and strict checker pass. See
`docs/RELEASE_420_EVIDENCE.md`.

**4.2.0 is live on PyPI, HF, ModelScope, GitHub and the Studio;
`verify_release.py` reports 0 failures. This hold is closed.**

## Why

The v6 base is materially better on held-out loss (bpb **1.1717** vs 4.1.0
general **1.4738**, -20.5%), but the routed product did not clear the 4.2.0
gate:

| SFT | safety | drift | both | turn | final | verdict |
|---|---:|---:|---:|---:|---:|---|
| 1,000 steps | 37/40 | 23.25% | 94.5% | 97.25% | 99.5% | reject |
| 2,000 steps | not run | 21.50% | 95.0% | 97.5% | 99.0% | multi fails final |
| 3,000 steps | **40/40** | **21.50%** | **95.0%** | **97.5%** | **99.0%** | hold on final |

The 2k and 3k 200-row multi metrics are identical; the multi path is largely
determined by the unchanged content/echo paths. The 3k checkpoint gate is
**promotable** (copy 0.81, key 0.845, content 0.293043, safety 40/40), but the
200-row multi final was **99.0%** against the 100% bar. The 1k SFT had final
99.5% but failed safety 37/40.

## Definitive 1,000-row result

The 1,000-row held-out set and three independent 3k SFT seeds were run on a
Vast.ai RTX 4090. Baseline 4.1.0 and candidates used best-of-2, seed 44:

| model | final | both | turn | drift | final McNemar p |
|---|---:|---:|---:|---:|---:|
| 4.1.0 baseline | **100.0%** | **91.4%** | **95.7%** | **20.35%** | — |
| seed 17 | 99.2% | 90.3% | 95.05% | 20.60% | 0.0078 |
| seed 23 | 99.2% | 90.3% | 95.05% | 22.15% | 0.0078 |
| seed 29 | 99.4% | 91.1% | 95.40% | 21.70% | 0.031 |

Pre-specified non-inferiority margins: final >=99.5%, both >=90.9%,
turn >=95.2%, drift <=20.85%. **0 of 3 seeds passed all margins.** The final
regression is statistically significant, not sampling noise.

**Decision: hold 4.2.0. 4.1.0 remains the public release. No stage, wheel,
manifest, tag or public post.** The 1,000-row protocol is in
`docs/MULTI_EVAL_1000_PROTOCOL.md`; paired stats are in
`research/results/eval1000_paired.json`.

## Evidence

- `research/results/gate_420_negative_gate.json` — 1k checkpoint gate, safety
  37/40.
- `research/results/gate_420_negative_product.json` — product_ok, copy 0.81,
  key 0.845.
- `research/results/gate_420_negative_multi.json` — 1k multi 99.5/94.5/23.25.
- `research/results/gate_420_negative_summary.json` — decision summary.
- `research/results/gate_420_3k_checkpoint_summary.json` — 3k safety 40/40.
- `research/results/sft300_v6base.json`, `_2k.json`, `_3k.json` — SFT sweeps.
- `research/results/eval1000_paired.json` — paired McNemar/bootstrap stats.
- `research/results/eval1000_v24.json` and `eval1000_s17/s23/s29.json` —
  1,000-row aggregate results.
- `docs/MULTI_EVAL_1000_PROTOCOL.md` — pre-specified non-inferiority rule.

## Decision rule

- No 4.2.0 stage, wheel, manifest, tag or public post until a checkpoint clears
  every bar.
- The 1,000-row three-seed run completed; **0/3 seeds passed** the
  non-inferiority margins. This is a stable regression, not a 200-row
  sampling artifact.
- Keep 4.1.0 and continue SFT/mix or routing work; do not relax the margins
  after seeing the result.
- The 6B OVH run remains gated on the 1.5B bpb (passed) and is independent of
  this product hold.
