# Pre-registration: JEPA Round7 - small-ring curriculum Step-JEPA latent instruction execution

Frozen 2026-12-21, before any training run of Round7, on branch
`research/jepa-round7` (created from `research/jepa-round6` commit `cb8871f5`,
which is based on product commit `230799a8`; separate worktree outside the
main checkout). Round6 already recorded NO-GO (all gates false; constant
majority predictions; implementation not broken). Round7 is a bounded,
explicitly easier curriculum follow-up aimed at a tangible positive signal:
either PASS (JEPA-specific extrapolation win) or PARTIAL (recurrent
architecture solves extrapolation but latent objective neutral), otherwise
NO-GO and stop JEPA research. Research only; no `cava_selfmaint` gate tally
impact and no capability/ASI claim.

## Frozen task and data

- Ring states 0..7 (`STATES=8`; exact-answer chance = 1/8 = 0.125).
- Four fixed instruction maps: `add 1`, `add 3`, `times 2`, `times 3` (mod 8).
- Prompt trace: `start S`, then instruction sentences
  `step ADD/TIMES A`, then a `query` token. No intermediate state or answer
  token is in the prompt; label = final state after executing all instructions.
- Vocabulary 15 tokens: PAD, START, STEP, ADD, TIMES, QUERY, STATE, numbers
  0..7; same `SentenceEncoder` (embedding + 2-slot `StepEncoder`).
- Training traces fresh per step with `random.Random(seed*101+17)`, starts
  uniform 0..7, operation uniformly one of the four maps.
- Pre-registered curriculum for 1000 steps (batch 64): steps 0-249 train depth
  {1}; steps 250-599 depths {1,2}; steps 600-999 depths {1,2,3}.
- Frozen eval suite produced before any training with
  `--freeze-eval --out artifacts/eval_frozen.json`:
  - eval seed `20261222`; depth seeds `20261222+depth`;
  - depths `[1, 2, 3, 4, 6, 8, 12, 16, 24, 32]`, 512 traces per depth;
  - canonical SHA-256
    `60365e12cb0fc32069198283065af106d1660f1dcbd82c3b6a1112748a5c544e`.
- Frozen trivial baselines reported on the same suite: chance (0.125),
  identity (predict start value), last-operand (predict last instruction
  amount mod 8).

## Models and frozen hyperparameters

Common config: `dim=64`, `heads=4`, `ff=256`, `slots=2`, `lr=1e-3` AdamW,
`batch=64`, `steps=1000`, gradient clip 1.0, seeds `0,1,2`. One local RTX
3050 job at a time.

1. `asjepa`: `RecurrentStepModel(use_latent=True)`; shared sentence encoder,
   recurrent `Block` cell, dense readout at every valid step; loss = dense state
   CE + MSE to EMA target encoder of true state sentences (decay .99, frozen
   target params) + 0.1 SIGReg; params 102,664 total / 84,936 trainable.
2. `recce`: identical architecture/readout, dense CE only (no latent target,
   no EMA encoder, no SIGReg); params 84,936.
3. `tokenlm`: causal transformer over flattened prompt tokens, embedding +
   positional embedding (128), 2 `Block`s `ff=192`, readout at query token,
   answer CE only; params 93,256 (9.8% above recurrent trainable budget).

## Pre-registered gates and decision

Primary metric: exact answer accuracy at true prompt length K, averaged over
seeds 0,1,2 on the same frozen eval suite.

- **G1 in-distribution:** `asjepa` depth-3 mean >= 0.85 AND `recce` depth-3
  mean >= 0.85 (both recurrent models learn the training depth range).
- **G2 extrapolation:** `asjepa` mean at depth 16 >= 0.80 and at depth 32
  >= 0.70.
- **G3 JEPA-specific contribution:** `asjepa` mean - `recce` mean >= 0.10 at
  both depth 16 and depth 32.
- **G4 vs token LM:** `asjepa` mean >= `tokenlm` mean + 0.20 at both depth 16
  and depth 32.

| outcome | rule |
|---|---|
| PASS | G1, G2, G3, G4 all pass (JEPA-specific extrapolation win) |
| PARTIAL | G1 and G2 pass, but G3 or G4 fails (recurrent architecture solves extrapolation; latent objective not demonstrated) |
| NO-GO | otherwise (G1 or G2 fails) |

Exploratory/non-gating: per-depth means at 1/2/4/6/8/12/24, per-seed variance,
training seconds, collapse metrics (`effective_rank`, `energy_fraction`,
`mean_cosine`) at depth 32. All outcomes are committed to the branch; no
product integration or capability claim without a separate applied gate.

## Frozen run order

1. `asjepa` seeds 0,1,2 -> temp `jepa_round7_artifacts/run_asjepa_s{seed}.json`
2. `recce` seeds 0,1,2
3. `tokenlm` seeds 0,1,2
4. `research/jepa_round7_aggregate.py` verifies eval SHA/configs, computes
   baselines + gates and writes `summary_round7.json`; result doc committed
   regardless of outcome.
