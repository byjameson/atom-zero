# Pre-registration: JEPA Round10 - fixed-depth sparse supervision

Frozen 2026-12-22, before any trained Round10 model is evaluated, on branch
`research/jepa-round10` (from Round9 `fdc68fbc` in the separate temp worktree).
Round8/9 PARTIAL because the depth curriculum trained final answers at depths
1,2,3, which effectively supervised early intermediate states for the shared
recurrent cell; JEPA latent prediction tied dense/final CE controls. Round10
removes the curriculum: train only fixed depth-4 traces for 500 steps. Pre-
registration engineering diagnostics on non-frozen random batches (seed 777,
not the frozen suite) showed at 500 steps: rolejepa_final ~.977-.996 across
depths 1..32, rolece_final ~.742-.844, rolece_dense 1.0; this motivates a
sparse-budget test where JEPA latent targets may causally improve learning and
extrapolation. Diagnostic used non-frozen random evaluation only; frozen
Round10 suite untouched before this freeze.

## Frozen task and data

- Mod-8 ring, ops add1/add3/times2/times3; prompt = start + instruction
  sentences + query (no states/answers).
- **Fixed-depth training**: every training trace has depth 4; batch 64; 500
  steps; fresh traces `random.Random(seed*101+17)`; no curriculum.
- Frozen eval suite generated before training with `--freeze-eval`:
  - eval seed `20261225`; depth seeds `20261225+depth`;
  - depths `[1, 2, 3, 4, 6, 8, 12, 16, 24, 32]`, 512 traces/depth;
  - canonical SHA-256
    `3306516007357d82436da43ea667a3043ab10fc7ceed4ef0da8ec1d221887059`.
- Frozen trivial baselines: chance 0.125, identity, last-operand.

## Models and frozen hyperparameters

Common config: `dim=64`, `heads=4`, `hidden=192`, `lm_ff=192`, `lm_layers=2`,
`lr=1e-3` AdamW, `batch=64`, `steps=500`, `train_depth=4`,
`schedule=fixed_depth`, gradient clip 1.0, seeds `0,1,2`, one local RTX 3050
job at a time.

1. `rolejepa_final` (`RoleLatentModel(use_latent=True)`, 88,840 total / 88,328
   trainable): loss = final-answer CE only at step 4 (true length) + JEPA MSE
   of each valid hidden state `h_t` to EMA target `target_amt(state_t)`.detach()
   for steps 1..4 + `0.1 * SIGReg(h_t)`; no dense per-step readout CE.
2. `rolece_final` (`RoleLatentModel(use_latent=False)`, 88,328): identical
   architecture; loss = final-answer CE only at step 4; no JEPA target/SIGReg.
3. `rolece_dense` (`RoleLatentModel(use_latent=False)`, 88,328): anchor with
   dense per-step state CE (proves architecture/task learnable).
4. `tokenlm`: causal token transformer (2 blocks, ff 192), final-answer CE;
   params 93,256.

## Pre-registered gates and decision

Primary metric: exact final-answer accuracy at true prompt length K, mean over
seeds 0,1,2 on the frozen eval suite.

- **G1 in-distribution:** `rolejepa_final` depth-4 mean >= 0.85 AND
  `rolece_dense` depth-4 mean >= 0.85.
- **G2 extrapolation:** `rolejepa_final` mean at depth 16 >= 0.80 and depth 32
  >= 0.60 AND `rolece_dense` depth-16 mean >= 0.80.
- **G3 JEPA-specific contribution:** `rolejepa_final` mean - `rolece_final`
  mean >= 0.10 at depth 4, depth 16 AND depth 32.
- **G4 vs token LM:** `rolejepa_final` mean >= `tokenlm` mean + 0.20 at both
  depth 16 and depth 32.

| outcome | rule |
|---|---|
| PASS | G1, G2, G3, G4 all pass (JEPA latent target causally improves sparse-budget learning/extrapolation) |
| PARTIAL | G1 and G2 pass, but G3 or G4 fails |
| NO-GO | otherwise (including anchor failure) |

Exploratory/non-gating: per-depth means at 1/2/3/6/8/12/24, per-seed variance,
training seconds, collapse metrics at depth 32. Results committed to branch
regardless; no product integration/capability claim without separate applied
gate.

## Frozen run order

1. `rolejepa_final` seeds 0,1,2 -> temp `jepa_round10_artifacts/run_rolejepa_final_s{seed}.json`
2. `rolece_final` seeds 0,1,2
3. `rolece_dense` seeds 0,1,2
4. `tokenlm` seeds 0,1,2
5. `research/jepa_round10_aggregate.py` verifies eval SHA/configs, computes
   baselines + gates -> `summary_round10.json`; result doc committed.
