# JEPA Round12 result: real-token skill-trace executor (NO-GO, anchor failed)

Branch `research/jepa-round12-apply` (from Round10 PASS `15087cc8`), frozen
prereg/code/eval manifest committed `64afd2e0`. All 12 pre-registered runs
completed on local RTX 3050 one at a time; every run verified frozen eval
manifest SHA-256
`b087df4e9dae25c711b4411c089d3282164689a96db7f03684cbbbf6ecbde586` and input
SHAs (`arith_train`, `date_train`, tokenizer `chat_en_bpe8k.json`,
`arith_holdout`, `date_holdout`). Summary:
`research/results/jepa_round12_summary.json`.

## Outcome

**NO-GO** - G1 false, G2 false, G3 false, G4 true. The pre-registered dense
per-step CE learnability anchor (`rolece_dense`) failed G1 badly: arith exact
.0367, date .0000 mean (threshold >=.70 each family; extraction .9533-.1.0).
All models stayed near-chance on exact final answers despite reasonable
extraction, so the comparison cannot isolate a JEPA effect and no product
branch is justified. Holdout was not tuned; frozen runs kept as-is.

Task: real BPE token (`data/chat_en_bpe8k.json`, vocab 8193 with `<mask>`)
skill-trace executor on `data/skills_v24`: arith_train (2400) + date_train
(2400) for training, frozen arith_holdout (100) + date_holdout (100) for
evaluation. Inputs contain prompt + steps with result spans (and later carried
operands) replaced by `<mask>`; models predict final answer tokens for
`rolejepa_final`/`rolece_final`/`tokenlm`, dense per-step results for
`rolece_dense`; `rolejepa_final` adds EMA latent MSE on all valid step states
+ 0.1 SIGReg. Frozen config: steps=800, batch=64, dim=64, heads=4, layers=2,
ff=192, hidden=192, dec_hidden=128, max_seq=128, max_answer_tokens=12,
lr=1e-3 AdamW, grad clip 1.0, ema_decay=0.99, sigreg_weight=0.1, stratified
32 arith + 32 date train samples per step, seeds 0,1,2.

| model (3 seeds mean) | params total/trainable | sec/run | train CE | arith exact | date exact | arith extract | date extract |
|---|---:|---:|---:|---:|---:|---:|---:|
| rolejepa_final | 1,880,961 / 1,248,129 | 109.8 | .9230 (jepa .2247, sig .0441) | .0300 | .0000 | .9767 | .9967 |
| rolece_final | 1,248,129 / 1,248,129 | 106.4 | .8440 | .0200 | .0000 | .9867 | .9800 |
| rolece_dense | 1,248,129 / 1,248,129 | 100.4 | .7943 | .0367 | .0000 | 1.0000 | .9533 |
| tokenlm | 1,148,673 / 1,148,673 | 26.2 | 1.0122 | .0000 | .0000 | .9967 | .7167 |

Per-seed rolejepa_final exact arith: [.05, .00, .04], date [0,0,0];
rolece_final arith [.02,.03,.01], date [0,0,0]; rolece_dense arith
[.05,.02,.04], date [0,0,0]; tokenlm arith/date [0,0,0] all seeds.
Collapse at eval: rolejepa_final effective_rank 9.21, energy_fraction .5414,
mean_cosine .4577; rolece_final 5.91 / .6968 / .3011; rolece_dense 8.53 /
.7948 / .2030; tokenlm not applicable.

## Gate evaluation

- **G1** FALSE: `rolece_dense` exact mean arith .0367, date .0000 (required
  >=.70 each family and extraction >=.95; anchor did not learn).
- **G2** FALSE: rolejepa_final - rolece_final = +.010 arith, +.000 date
  (combined +.005), below .10; ceiling rule not triggered.
- **G3** FALSE: rolejepa_final - tokenlm = +.030 arith, +.000 date (combined
  +.015), below .10.
- **G4** TRUE: collapse effective_rank 9.21 >= 8 and energy_fraction .541 >=
  .05; extraction arith .9767/date .9967 >=.95; this alone is not a win.

## Reading and next step

The real-token, from-scratch 1.25M-parameter executor did not learn either
family within the frozen 800-step/64-batch budget even with dense per-step CE
(loss still ~.8, outputs look like generic/wrong dates, not learned calendar
arithmetic). Because the anchor failed, the result is NO-GO rather than
evidence against JEPA; no holdout tuning was done. Before another
pre-registered attempt (new round, new frozen eval seed/manifest; do not reuse
Round12 holdout): run train-only diagnostics to distinguish an implementation
bug from under-training/architecture-task mismatch (e.g., longer budget/larger
model/curriculum, simpler subset or more supervised arithmetic patterns), and
only freeze a new round once a dense anchor demonstrably learns on a
train-derived dev slice. No product integration or capability claim.
