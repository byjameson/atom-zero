# Pre-registration: JEPA Round6 - recurrent Step-JEPA latent instruction execution

Frozen 2026-12-21, before any training run of the Round6 comparison, on
branch `research/jepa-round6` (base commit `230799a8`, separate worktree
outside the main checkout). This is research only: it does not touch the
`cava_selfmaint` gate tally, does not claim capability/ASI/RSI, and all
results (pass or fail) are committed to the branch.

## Why this experiment

JEPA dense retrieval ended NO-GO on 2026-12-21 (round5 Stage B failed; dense
remained below lexical top1 on every frozen slice and applied hybrid tied
lexical with latency cost). Reopening JEPA requires a genuinely new
architecture/objective rather than paraphrase generation or the hybrid head.
Round6 tests the StepJEPA-style direction named in that verdict: a recurrent
latent step model that executes instruction traces in representation space
(without intermediate states or the answer in the prompt) and predicts each
next state latent, compared against a matched recurrent dense-CE ablation and
a causal token LM.

## Frozen task and data

- Ring states 0..31 (`STATES=32`, chance exact answer = 1/32 = 0.03125).
- Every trace is a text instruction sequence on the ring:
  `start S` then `step t add A` or `step t times A` instructions followed by a
  `query` token. The prompt contains no intermediate state and no answer; the
  label is the final state after executing all instructions.
- Vocabulary 39 tokens: PAD, START, STEP, ADD, TIMES, QUERY, STATE, numbers
  0..31. Sentences are encoded by a shared `StepEncoder` (2 attention-pooled
  latent slots); models never see state targets as prompt tokens.
- Training traces: fresh sampled per step with `random.Random(seed*101+17)`,
  depths sampled uniformly from `{2,3,4,5,6}` (max training depth 6), starts
  uniform over 32, operations add/times uniformly, amounts uniform 2..9.
- Frozen eval suite produced before training with
  `--freeze-eval --out artifacts/eval_frozen.json`:
  - eval seed `20261221`; depth seeds `20261221+depth`;
  - depths `[4, 6, 8, 12, 16, 24, 32]`, 512 traces per depth;
  - canonical SHA-256
    `1281d111ff8892184c0b72746cc15d8f879313271a3efed2e182fe86cfe27fd4`.
- Frozen trivial baselines to report on the same suite: chance (1/32),
  identity (predict start value), last-operand (predict last amount mod 32),
  and single-state frequency majority.

## Models and equal-budget configuration

Common config frozen: `dim=64`, `heads=4`, `ff=256`, `slots=2`, `lr=1e-3`
AdamW, `batch=64`, `steps=1500`, gradient clip 1.0, seeds `0, 1, 2`,
train depths 2..6, eval samples 512. One local RTX 3050 job at a time.

1. `asjepa` (`RecurrentStepModel`, `use_latent=True`):
   - shared `SentenceEncoder` (embedding + `StepEncoder`) for start,
     instruction and target state sentences;
   - `h_0 = start_proj(encode(start))`; for each instruction `t`,
     `h_t = LayerNorm(Block(combine([h_{t-1}, inst_proj(encode(instruction_t))])) + h_{t-1})`;
   - dense readout `Linear(64, 32)` on every valid `h_t`;
   - loss = dense state CE + `MSE(h_t, target_encoder(state_t).detach())`
     + `0.1 * SIGReg(h_t)`; target encoder is an EMA copy of the sentence
     encoder (`decay=0.99`), parameters frozen (not in the trained budget);
   - parameters: total 107,296 / trainable 88,097.
2. `recce` (`RecurrentStepModel`, `use_latent=False`): identical sentence
   encoder, recurrent cell, readout and dense state CE; no JEPA target, EMA
   encoder or SIGReg; parameters 88,097.
3. `tokenlm`: causal token transformer over flattened prompt tokens
   (embedding + positional embedding 128, 2 `Block`s with `ff=192`, readout
   at the query token), trained with answer CE only; parameters 96,352
   (trainable budget within 9.4% of `asjepa`; `asjepa` carries the frozen EMA
   target encoder).

## Metrics and pre-registered gates

Primary metric: exact answer accuracy (argmax readout at the true prompt
length K for every depth K), averaged over seeds 0,1,2 (paired eval suite).

- **G1 in-distribution:** `asjepa` mean accuracy at depth 6 >= 0.80 AND
  `asjepa` depth-6 mean >= `recce` depth-6 mean - 0.05.
- **G2 extrapolation (latent objective):** `asjepa` mean accuracy at depth 16
  >= 0.50 and at depth 32 >= 0.40, AND
  `asjepa` depth-32 mean - `recce` depth-32 mean >= 0.10.
- **G3 vs token LM:** `asjepa` mean accuracy at each of depths 16 and 32
  >= `tokenlm` mean at that depth + 0.20.
- **G4 non-collapse:** at depth 32, `asjepa` `collapse_metrics` effective
  rank >= 8.0 and energy fraction >= 0.05.

Decision bands:

| outcome | rule |
|---|---|
| PASS | G1, G2, G3 and G4 all pass |
| PARTIAL | G2 and G3 pass, but G1 or G4 fails |
| NO-GO | otherwise |

Exploratory (not gating): means/per-seed values at depths 8/12/24, loss
trajectories, train seconds, per-seed variance. No theorem/capability claim
beyond these frozen gates; any integration into Atom Zero needs a separate
pre-registered applied gate (validation gain, standard-slice non-regression,
end-to-end applied gain without refusal/latency cost).

## Run order (frozen)

1. `asjepa` seeds 0,1,2 (sequential GPU jobs; outputs
   `run_asjepa_s{seed}.json` in temp artifacts).
2. `recce` seeds 0,1,2.
3. `tokenlm` seeds 0,1,2.
4. Aggregate script reads the 9 JSON outputs, verifies `eval_sha256` matches
   the frozen SHA and configs match this pre-registration, computes the gate
   table and baselines, writes `summary_round6.json`; commit the result doc
   and summary to the branch regardless of outcome.
