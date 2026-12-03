# 4.2.0 hold — 2026-12-03

**Status: not released. 4.1.0 remains the public release.**

## Why

The v6 base is materially better on held-out loss (bpb **1.1717** vs 4.1.0
general **1.4738**, -20.5%), but the routed product did not clear the 4.2.0
gate:

| SFT | safety | drift | both | turn | final | verdict |
|---|---:|---:|---:|---:|---:|---|
| 1,000 steps | 37/40 | 23.25% | 94.5% | 97.25% | 99.5% | reject |
| 2,000 steps | not run | 21.50% | 95.0% | 97.5% | 99.0% | multi fails final |
| 3,000 steps | **40/40** | **21.50%** | **95.0%** | **97.5%** | **99.0%** | hold on final |

The 2k and 3k multi metrics are identical; the multi path is largely
determined by the unchanged content/echo paths. The 3k checkpoint gate is
**promotable** (copy 0.81, key 0.845, content 0.293043, safety 40/40), but
multi final is **99.0%** against the 100% bar. The 1k SFT had final 99.5% but
failed safety 37/40.

**Decision: hold 4.2.0. 4.1.0 remains the public release. No stage, wheel,
manifest, tag or public post.**

An external review of the 198/200 final result puts the 95% Wilson interval at
about **96.4–99.7%** and a paired McNemar test at **p=0.50**: the 1 pp drop is
not statistically significant, but equivalence is not proven. The correct
next gate is a larger, independent multi-turn set (target 1,000 held-out
dialogues) with three training seeds and a pre-specified regression tolerance;
the 100% bar should not be relaxed after seeing this result.

## Evidence

- `research/results/gate_420_negative_gate.json` — 1k checkpoint gate, safety
  37/40.
- `research/results/gate_420_negative_product.json` — product_ok, copy 0.81,
  key 0.845.
- `research/results/gate_420_negative_multi.json` — 1k multi 99.5/94.5/23.25.
- `research/results/gate_420_negative_summary.json` — decision summary.
- `research/results/gate_420_3k_checkpoint_summary.json` — 3k safety 40/40.
- `research/results/sft300_v6base.json`, `_2k.json`, `_3k.json` — SFT sweeps.

## Decision rule

- No 4.2.0 stage, wheel, manifest, tag or public post until a checkpoint clears
  every bar.
- A 43/45/46 multi-seed run was started on Colab, but the 200-row gate
  already fails and the Colab run was too slow to produce a complete set; it
  is not used for this decision. The next gate should use a larger independent
  set (target 1,000 held-out dialogues) and three training seeds, with a
  pre-specified regression tolerance.
- If the baseline also varies below 100% on that larger set, revise the gate
  to a confidence-interval rule in a separate, documented policy change; do
  not silently weaken it.
- If the candidate is a stable regression on final, keep 4.1.0 and continue
  SFT/mix or routing work.
- The 6B OVH run remains gated on the 1.5B bpb (passed) and is independent of
  this product hold.
