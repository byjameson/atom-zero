# Pre-registration: JEPA Round12 - real-token skill-trace latent executor (Candidate A)

Frozen 2026-12-22, before any trained Round12 model is evaluated on the
frozen holdouts, on branch `research/jepa-round12-apply` (separate temp
worktree; base commit `15087cc8`, Round10 PASS) outside the main checkout.
This is the recommended Candidate A applied-branch experiment from the JEPA
design proposal: test whether the Round10 synthetic sparse-supervision JEPA
advantage survives real BPE tokens, real repo prompts, and the frozen
`data/skills_v24` holdouts. It is research only: no product integration,
dense-retrieval change (Round5 NO-GO remains), capability, ASI/RSI or
Terminal-Bench claim follows from this experiment or a PASS here.

Pre-registration engineering diagnostics before this freeze were CPU-only,
tiny-dimension, non-frozen train/dev smoke checks (seeds 0, 777/11; no
holdout file reads/evaluation) verifying shapes, loss parts and training/eval
plumbing. No trained model touched the frozen holdouts before this freeze and
no holdout-driven tuning was done.

## Frozen data, inputs and split discipline

- Training only: `data/skills_v24/arith_train.jsonl` (2400 rows) +
  `data/skills_v24/date_train.jsonl` (2400 rows). `*_mix.jsonl`, replay/control
  data and all holdouts are excluded from training.
- Frozen holdouts: `data/skills_v24/arith_holdout.jsonl` (100 rows,
  templates h1/h2/h3/h4 = 43/25/25/7) + `data/skills_v24/date_holdout.jsonl`
  (100 rows, templates h1/h2/h3/h4 = 24/29/26/21). Holdout files are read only
  to build the frozen eval manifest (`--freeze-eval`) before any trained run,
  and for final evaluation in the 12 pre-registered runs after training.
  Training never opens holdout files; `--diagnostic` never opens holdout files.
- Input file SHA-256 values (verified against
  `data/skills_v24/manifest.json` before parsing each file):
  - `arith_train`: `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`
  - `date_train`: `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`
  - `arith_holdout`: `9e628f3be428969d70ed6c18dfb58504c5c3e4fe4f9dbb7c0331bc2c9bd28d38`
  - `date_holdout`: `950598196bd8b46376075811d6ffe8869aadb9b1b1be86e3434e946b73a9cc42`
  - `skills_v24/manifest.json`: `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf`
- Tokenizer: `data/chat_en_bpe8k.json` (8k byte-level BPE, base vocab 8192),
  SHA-256 `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`.
  One additional special token `<mask>` is added in memory (id `8192`, total
  vocab `8193`); existing special ids: PAD `<|user|>` = 0, BOS `<|assistant|>`
  = 1, EOS `<|end|>` = 2. No data files are modified.
- Canonical eval manifest: `research/jepa_round12_eval_manifest.json`,
  generated once with `--freeze-eval` before this prereg commit. It records
  all input SHAs above, tokenizer metadata/SHA, train/holdout counts and
  per-template counts, normalized prompt-overlap audit, masking/step schema,
  and canonical holdout token-tensor SHA-256
  `b087df4e9dae25c711b4411c089d3282164689a96db7f03684cbbbf6ecbde586`.
  The canonical eval SHA is SHA-256 over the sorted-key compact JSON of all
  200 holdout rows mapped to token ids: prompt ids, each masked step ids,
  each gold step ids, each step result target ids (result tokens + EOS), final
  target ids (final tokens + EOS), check kind/value, prompt/answer/final
  strings, id and template, in fixed `arith` then `date` file order. Final
  run JSONs and the aggregate must match this SHA and manifest input SHAs.
- Split audit: normalized prompts (`" ".join(text.lower().split())`, same as
  `research/build_skill_mix_v24.py`) of all 4800 train rows and 200 holdout
  rows are disjoint: overlap `0`, unique train prompts 4800, unique holdout
  prompts 200, Jaccard `0.0`. The code asserts this before freezing.
- Diagnostic/smoke discipline (non-gating): only train/dev rows or random
  batches with fixed seeds `777` (diagnostic sample) and `11` (split/dev
  seed), explicitly `--diagnostic` and `--device cpu` for tiny plumbing
  checks; diagnostic JSONs are marked `diagnostic: true, frozen_eval: false`,
  contain no frozen `eval_sha256`, and are rejected by the aggregate. No
  holdout tuning or model selection is permitted.

## Frozen schema and masking spec

Inspected actual `skills_v24` schema (do not guess fields): every row has
`id, skill, prompt, answer, final, template, split`; holdout also has
`check = {kind: integer|iso_date, value}`.

- `answer` is split at the final `. Answer:` suffix; the final string must
  equal the last step result and `row["final"]` (verified for all train and
  holdout rows).
- `arith`: trace body split on `;` into per-operation steps
  `lhs = result` (train a1-a8 all 2 steps; 93/100 holdout rows 2 steps, 7
  template-h4 rows 1 step `lhs = result`). Each step's result span (after the
  last `=`) is replaced by the single token `<mask>`; in steps after the first,
  every standalone occurrence of the previous step result in `lhs` is also
  replaced by `<mask>`. Schema adaptation: carried operand is the first
  operand in subtraction templates (`69 - 9` -> `<mask> - 9`), the second
  operand in a3/add templates (`10 + 56` -> `10 + <mask>`), and in 2/2400
  train rows both operands equal the previous result (`30 + 30`,
  `18 + 18`); both occurrences are masked to avoid exposing the intermediate
  result. All 93 multi-step holdout rows have exactly one carried occurrence.
- `date`: the trace body is one step block
  `Start <date>; <op> <n> <days|weeks> = result`; only the result span after
  `=` is replaced by `<mask>`; the start date and operation are prompt-given.
- Online input is the original `prompt` plus the masked step blocks only.
  Masked examples: `23 x 3 = <mask>`, `<mask> - 9 = <mask>`,
  `<mask> + 9 = <mask>`, `Start 2029-09-07; add 113 days = <mask>`.
- Gold step strings keep the real result and carried operand (e.g.
  `23 x 3 = 69`, `69 - 9 = 60`, `Start 2029-09-07; add 113 days = 2029-12-29`).
  They are used only as dense CE labels (`rolece_dense`), or encoded by the
  frozen EMA target encoder for `rolejepa_final` JEPA targets; they never
  enter the online encoder/decoder input. Final target tokens =
  `tokenizer.encode(final).ids + [EOS]`; dense step result targets =
  `tokenizer.encode(step_result).ids + [EOS]` (last step result == final).
- TokenLM stream: `prompt ids + sep + (masked step ids + sep for each step) +
  [BOS] + final target ids (incl. EOS)`, where `sep` = newline token ids from
  `tokenizer.encode("\n").ids` (currently `[201]`). Loss only on final answer
  target positions (including EOS).

## Models and frozen hyperparameters

Frozen common config: `steps=800`, `batch=64`, `dim=64`, `heads=4`,
`layers=2`, `ff=192`, `hidden=192`, `dec_hidden=128`, `max_seq=128`,
`max_answer_tokens=12`, `lr=1e-3` AdamW (default betas/weight decay),
gradient clip norm `1.0`, `ema_decay=0.99`, `sigreg_weight=0.1`,
`schedule=fixed_steps`, `train_sampling=stratified_half_per_family`
(32 arith + 32 date train rows sampled with
`random.Random(seed*101+17)` draws from the 2400-row family files, with
replacement, no curriculum), `eval_batch=64`, seeds `0,1,2`, one local RTX
3050 job at a time. `steps=800` was frozen (within the proposal's 500-1000
budget) because the real-token autoregressive output decoder over 8193
tokens is trained from scratch (~10.7 epochs over 4800 train traces at
batch 64); one config is frozen, no tuning.

1. `rolejepa_final` (`SkillLatentExecutor(use_latent=True)`): total
   1,880,961 / trainable 1,248,129 params.
   - `TokenEncoder`: `Embedding(8193,64)` (padding_idx 0) + positional
     `Embedding(128,64)` + 2 causal `Block(64,4,ff=192,causal_sdpa=True)` +
     `LayerNorm(64)` + `StepEncoder(dim=64, slots=1, heads=4)` attention
     pooling. Right-padded causal encoding makes each segment independent of
     batch/padding; pooling mask excludes padding.
   - `h_0 = TokenEncoder(prompt tokens)`; `u_t = TokenEncoder(masked step t
     tokens)`; shared recurrence `h_t = LN(h_{t-1} + cell([h_{t-1}, u_t]))`
     with `cell: Linear(128,192)->GELU->Linear(192,128)->GELU->Linear(128,64)`.
   - Autoregressive token decoder conditioned on `h_t`: starts at `h_t`, prev
     token BOS; `s_j = LN(s_{j-1} + dec_cell([s_{j-1}, tok_embed(prev_j)]))`
     with `dec_cell: Linear(128,128)->GELU->Linear(128,64)->GELU`,
     `readout=Linear(64,8193)`; shares `tok_embed` with the encoder.
   - Target encoder: frozen EMA copy of the whole `TokenEncoder`
     (non-trainable), initialized from the online encoder; `ema_update`
     (decay 0.99) after each optimizer step; forward under `no_grad` on gold
     step strings; targets detached.
   - Loss = final-answer token CE at the last valid step `h_T` (target tokens
     = final tokens + EOS) + MSE over every valid step `h_t` to
     `target_encoder(gold_step_t).detach()` + `0.1 * SIGReg(h_t valid
     flattened)`. No intermediate/dense CE.
2. `rolece_final` (`use_latent=False`): 1,248,129 trainable (1,248,129 total),
   identical online architecture/decoder; loss = final-answer token CE only;
   no target encoder/EMA/JEPA/SIGReg.
3. `rolece_dense` (`use_latent=False`): 1,248,129 total, identical online
   architecture; loss = dense token CE over all valid steps' result tokens
   (result tokens + EOS; mean over all valid target tokens); no JEPA/SIGReg.
4. `tokenlm`: matched causal `SkillTokenLM`: `Embedding(8193,64,
   padding_idx=0)` + `Embedding(128,64)` + 2 causal
   `Block(64,4,ff=192,causal_sdpa=True)` + `LayerNorm(64)` +
   untied `Linear(64,8193)`; 1,148,673 params (within 8.0% of executor
   trainable params). Loss = causal next-token CE only on final-answer token
   positions (including EOS) of the stream above.

Generation for all models is deterministic greedy argmax up to
`max_answer_tokens=12`, stopping at EOS; strict final-answer extraction uses
the rules from `research/eval_skill_trace.py` (`extract_final`, `extract_ok`,
`score` with `row["check"]["kind"]`/`value`).

## Metrics and frozen gates

Per-run JSON records config, model/seed, params/trainable, seconds, device,
`eval_sha256`, manifest/input/tokenizer SHAs, last loss parts, per-row
predictions, per-family and per-template exact/extracted counts and rates,
and collapse metrics (`effective_rank`, `energy_fraction`, `mean_cosine` from
`collapse_metrics` over all holdout valid `h_t` for recurrent models;
tokenlm N/A).

Primary metric: exact final-answer rate per family (100 frozen holdout rows
each), mean over seeds 0,1,2 (rates rounded to 4 decimals for reporting).
Combined = mean of the two family rates (equal 100-row families, equivalent
to 200-row rate). Per-template rates are reported but exploratory/non-gating.
Extraction rate = valid-shape final answer extractable / total.

- **G1 dense anchor learnability:** `rolece_dense` mean exact rate >= 0.70
  on arith AND >= 0.70 on date, AND `rolece_dense` mean extraction rate
  >= 0.95 on each family.
- **G2 JEPA-specific contribution:** per-family gap =
  `rolejepa_final - rolece_final`; combined gap =
  `rolejepa_final combined - rolece_final combined`. G2 component is true if
  (both family gaps >= 0.10) OR (combined gap >= 0.10 AND neither family gap
  < -0.02). **Ceiling rule:** if `rolece_final` mean exact rate >= 0.90 on
  any family, the ceiling rule is triggered; that family's G2 is treated as
  uninformative, G2 is forced false, and the overall outcome is NO-GO
  (inconclusive about JEPA; no holdout tuning).
- **G3 vs matched token LM:** per-family gap =
  `rolejepa_final - tokenlm`; combined gap = combined difference. G3 is true
  if (both family gaps >= 0.10) OR (combined gap >= 0.10 AND neither family
  gap < 0.0; no family regression).
- **G4 health:** `rolejepa_final` collapse mean `effective_rank >= 8.0` AND
  `energy_fraction >= 0.05`, AND `rolejepa_final` mean extraction rate
  >= 0.95 on each family. Collapse/extraction for all models are reported;
  gating collapse is on the primary JEPA model as in Round6/Round10.

Outcome rule:

| outcome | rule |
|---|---|
| PASS | G1, G2, G3, G4 all true |
| PARTIAL | G1 and G2 true, but G3 or G4 false |
| NO-GO | otherwise (including anchor/ceiling failure) |

Frozen trivial baselines computed from holdout rows in aggregate: majority
final answer per family; copy first/last prompt integer (arith); copy prompt
date (date). Historical references only (not tuned): v11b s23 arith 3/100,
date 4/100; v24 A arith 86/100, date 1/100; v24 AB arith 89/100, date
15/100 (`docs/V24_EXPERIMENT_LOG.md`). Results committed to branch regardless
of outcome; no product integration/capability claim without separate
pre-registered applied gates.

## Frozen run order

One local RTX 3050 job at a time (check `nvidia-smi` before each), outputs to
temp `C:\Users\biris\AppData\Local\Temp\opencode\jepa_round12_artifacts\`:

1. `rolejepa_final` seeds 0,1,2 -> `run_rolejepa_final_s{seed}.json`
2. `rolece_final` seeds 0,1,2 -> `run_rolece_final_s{seed}.json`
3. `rolece_dense` seeds 0,1,2 -> `run_rolece_dense_s{seed}.json`
4. `tokenlm` seeds 0,1,2 -> `run_tokenlm_s{seed}.json`
5. `research/jepa_round12_aggregate.py --artifacts <dir> --out
   research/results/jepa_round12_summary.json` verifies frozen manifest/input
   SHAs, recomputes canonical holdout SHA, verifies all 12 run configs/SHAs,
   computes baselines, per-family/per-template/per-seed stats, collapse
   means, gates and ceiling rule -> `summary_round12.json`. Result doc
   `docs/JEPA_ROUND12.md` committed after runs; failures/partials are kept
   with exact counts/hashes/blockers.

Exploratory/non-gating: per-template rates, per-seed variance, training
seconds, all-model collapse/extraction, trivial baselines, loss parts;
diagnostics limited to train/dev random batches seeds 777/11 with no holdout
reads or tuning. Diagnostic JSONs are not accepted as final runs.
