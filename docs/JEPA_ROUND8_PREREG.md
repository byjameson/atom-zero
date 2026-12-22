# Pre-registration: JEPA Round8 - role-slot recurrent latent executor

Frozen 2026-12-22, before any trained Round8 model is evaluated, on branch
`research/jepa-round8` (created from `research/jepa-round7` commit `9b81af16`
in the separate temp worktree outside the main checkout). Round6/7 recorded
NO-GO because the shared-token attention-pooled sentence encoder could not
learn even shallow instruction execution. Pre-registration engineering
diagnostics (random fresh batches, no trained model evaluated on the frozen
Round8 suite except a 2-step random-init plumbing smoke) showed a direct
role-slot model learns depth-1 in 100 steps; a role-slot gated recurrence
reaches depth 1-3 accuracy 1.0/1.0/1.0 and extrapolates to fresh depth4=1.0,
depth8=.955, depth16=.887 under a depth-1->3 curriculum with dense CE. Round8
freezes a new evaluation suite and compares the JEPA objective vs matched
controls. Research only; no `cava_selfmaint` tally impact, no capability/ASI
claim without separate applied gates.

## Frozen task and data

- Ring states 0..7 (`STATES=8`; exact-answer chance = 1/8 = 0.125).
- Four fixed instruction maps: `add 1`, `add 3`, `times 2`, `times 3` (mod 8).
- Prompt: `start S` + instruction sentences `step ADD/TIMES A` + `query` token;
  NO intermediate state or answer tokens. Label = final state after executing all
  instructions.
- Vocabulary 15 tokens (PAD, START, STEP, ADD, TIMES, QUERY, STATE, numbers
  0..7). Training traces fresh per step with `random.Random(seed*101+17)`,
  starts uniform 0..7, operation uniformly one of the four maps.
- Frozen curriculum for 1000 steps (batch 64): steps 0-249 depth {1};
  steps 250-599 depths {1,2}; steps 600-999 depths {1,2,3}.
- Frozen eval suite generated before training with `--freeze-eval`:
  - eval seed `20261223`; depth seeds `20261223+depth`;
  - depths `[1, 2, 3, 4, 6, 8, 12, 16, 24, 32]`, 512 traces per depth;
  - canonical SHA-256
    `bd5b9879d85481ced1c70cea32ccb470bc70c23b8281a90b29c109959bde4180`.
  - A 2-step random-init plumbing smoke ran this suite (chance-level output)
    before freeze only to check shapes; no trained Round8 model touched it.
- Frozen trivial baselines reported on the same suite: chance (0.125), identity
  (predict start), last-operand (predict last amount mod 8).

## Models and frozen hyperparameters

Common config: `dim=64`, `heads=4`, `hidden=192` (role cell width), `lm_ff=192`,
`lm_layers=2`, `lr=1e-3` AdamW, `batch=64`, `steps=1000`, gradient clip 1.0,
seeds `0,1,2`. One local RTX 3050 job at a time.

1. `rolejepa` (`RoleLatentModel`, `use_latent=True`): role embeddings for
   start value/op/amount; `inst_proj` maps (op, amount) to 128-d instruction
   latent; cell `Linear(192,192)->GELU->Linear(192,128)->GELU->Linear(128,64)`
   with residual LayerNorm; dense readout at every valid step. Loss = dense
   state CE + MSE(`h_t`, EMA target `target_amt(state_t)`.detach()) +
   `0.1 * SIGReg(h_t)`; target `target_amt` is an EMA copy (decay 0.99) of the
   model's `amt_e` number-embedding table (frozen from gradient).
   Params: total 88,840 / trainable 88,328.
2. `rolece` (`RoleLatentModel`, `use_latent=False`): identical architecture and
   dense state CE without JEPA MSE, EMA target table or SIGReg; params 88,328.
3. `tokenlm`: causal token transformer over flattened prompt tokens
   (embedding + positional embedding, 2 `Block`s `ff=192`, readout at query
   token), answer CE only; params 93,256 (5.6% above recurrent trainable
   budget).

## Pre-registered gates and decision

Primary metric: exact answer accuracy at true prompt length K, averaged over
seeds 0,1,2 on the same frozen eval suite.

- **G1 in-distribution:** `rolejepa` depth-3 mean >= 0.85 AND `rolece` depth-3
  mean >= 0.85.
- **G2 extrapolation:** `rolejepa` mean at depth 16 >= 0.80 and depth 32
  >= 0.60.
- **G3 JEPA-specific contribution:** `rolejepa` mean - `rolece` mean >= 0.10
  at both depth 16 and depth 32.
- **G4 vs token LM:** `rolejepa` mean >= `tokenlm` mean + 0.20 at both depth 16
  and depth 32.

| outcome | rule |
|---|---|
| PASS | G1, G2, G3, G4 all pass (JEPA-specific extrapolation win) |
| PARTIAL | G1 and G2 pass, but G3 or G4 fails (role-slot recurrent architecture solves extrapolation; JEPA objective not demonstrated) |
| NO-GO | otherwise (G1 or G2 fails) |

Exploratory/non-gating: per-depth means at 1/2/4/6/8/12/24, per-seed variance,
training seconds, collapse metrics (`effective_rank`, `energy_fraction`,
`mean_cosine`) at depth 32. Results committed to the branch regardless of
outcome; no product integration or capability claim without a separate applied
gate.

## Frozen run order

1. `rolejepa` seeds 0,1,2 -> temp `jepa_round8_artifacts/run_rolejepa_s{seed}.json`
2. `rolece` seeds 0,1,2
3. `tokenlm` seeds 0,1,2
4. `research/jepa_round8_aggregate.py` verifies eval SHA/configs, computes
   baselines + gates and writes `summary_round8.json`; result doc committed.
