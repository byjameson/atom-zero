# Pre-registration: JEPA Round9 - final-answer supervision only

Frozen 2026-12-22, before any trained Round9 model is evaluated, on branch
`research/jepa-round9` (from `research/jepa-round8` commit `91bf8d49` in the
separate temp worktree; Round8 diagnostic/Round8 PARTIAL already recorded).
Round8 showed a role-slot recurrent model reaches 1.000 at depths 1..32 when
dense per-step state CE supervises every step, but JEPA vs CE-only gap was
<.01 (G3 failed; PARTIAL). Round9 removes intermediate state CE supervision so
the JEPA latent objective is the only dense internal training signal; tests
whether it causally improves extrapolation under final-answer-only supervision.

## Frozen task and data

- Same mod-8 ring task as Round8: states 0..7, ops add1/add3/times2/times3,
  prompt = start sentence + instruction sentences + query (no states/answers).
- Training curriculum over 1000 steps, batch 64: steps 0-249 depth 1; steps
  250-599 depths 1-2; steps 600-999 depths 1-3; fresh traces with
  `random.Random(seed*101+17)`.
- New frozen eval suite generated before training with `--freeze-eval`:
  - eval seed `20261224`; depth seeds `20261224+depth`;
  - depths `[1, 2, 3, 4, 6, 8, 12, 16, 24, 32]`, 512 traces/depth;
  - canonical SHA-256
    `1440db3eadc8e6f3a89426c2a13cf54381a1bfd3059b72de2df04e8c15cb63e5`.
- Frozen trivial baselines: chance 0.125, identity, last-operand.
- No trained Round9 model evaluated on the frozen suite before this freeze;
  only unit/shape tests on tiny batches use separate random data.

## Models and frozen hyperparameters

Common config: `dim=64`, `heads=4`, `hidden=192`, `lm_ff=192`, `lm_layers=2`,
`lr=1e-3` AdamW, `batch=64`, `steps=1000`, grad clip 1.0, seeds `0,1,2`, one
local RTX 3050 job at a time.

1. `rolejepa_final` (`RoleLatentModel`, `use_latent=True`): RoleLatentModel
   (steps 88,840 total / 88,328 trainable); loss = **final-answer CE only** at
   true length + MSE(`h_t`, EMA target `target_amt(state_t)`.detach()) over all
   valid steps + `0.1 * SIGReg(h_t)` (no dense intermediate readout CE).
2. `rolece_final` (`RoleLatentModel`, `use_latent=False`): identical
   architecture; loss = **final-answer CE only** (no JEPA target/SIGReg);
   params 88,328.
3. `rolece_dense` (`RoleLatentModel`, `use_latent=False`, dense CE): anchor
   control with per-step dense state CE (Round8 architecture proof); params
   88,328.
4. `tokenlm`: causal token transformer (2 blocks, ff 192), final-answer CE;
   params 93,256.

## Pre-registered gates and decision

Primary metric: exact final-answer accuracy at true prompt length K, mean over
seeds 0,1,2 on the frozen eval suite.

- **G1 in-distribution:** `rolejepa_final` depth-3 mean >= 0.85 AND
  `rolece_dense` depth-3 mean >= 0.85 (anchor).
- **G2 extrapolation:** `rolejepa_final` mean at depth 16 >= 0.80 and depth 32
  >= 0.60 AND `rolece_dense` depth-16 mean >= 0.80 (anchor).
- **G3 JEPA-specific contribution:** `rolejepa_final` mean - `rolece_final`
  mean >= 0.10 at both depth 16 and depth 32.
- **G4 vs token LM:** `rolejepa_final` mean >= `tokenlm` mean + 0.20 at both
  depth 16 and depth 32.

| outcome | rule |
|---|---|
| PASS | G1, G2, G3, G4 all pass (JEPA objective causally helps under final-only supervision) |
| PARTIAL | G1 and G2 pass, but G3 or G4 fails |
| NO-GO | otherwise (including dense anchor failure) |

Exploratory/non-gating: per-depth means at 1/2/4/6/8/12/24, per-seed variance,
training seconds, collapse metrics at depth 32. Results committed to branch
regardless; no product integration/capability claim without separate applied gate.

## Frozen run order

1. `rolejepa_final` seeds 0,1,2 -> temp `jepa_round9_artifacts/run_rolejepa_final_s{seed}.json`
2. `rolece_final` seeds 0,1,2
3. `rolece_dense` seeds 0,1,2
4. `tokenlm` seeds 0,1,2
5. `research/jepa_round9_aggregate.py` verifies eval SHA/configs, computes
   baselines + gates -> `summary_round9.json`; result doc committed.
