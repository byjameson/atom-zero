# Pre-registration: Applied Round1 - learned latent skill fallback (Candidate A)

Frozen 2026-12-23, before any trained Applied Round1 model is evaluated on
the frozen eval split, on branch `research/jepa-applied-round1` in the
existing temp worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_wt`
(base commit `03f0681c`, Round16 PASS; local-only; no push). Preparation scope
was CPU contract tests + manifest freeze only: no final training run and no
frozen-eval accuracy evaluation was performed before this commit.

## Evidence context (Round14/15/16 PASS)

This is the first applied branch of the JEPA line, following the proposal
`docs/JEPA_APPLIED_DESIGN_2026-12-23.md` (Candidate A, ranked 1). Prior
real-token generated-task evidence:

| Round | Task / model | rolejepa_final | rolece_final | rolece_dense | tokenlm | G2 gap |
| --- | --- | --- | --- | --- | --- | --- |
| 14 | generated arith, 1000 steps, seed 1414 | .6339 | .4017 | .8187 | .0478 | +.2322 |
| 15 | fresh seed/split replication, 1000 steps | .6108 | .3689 | .7904 | .0459 | +.2419 |
| 16 | generated arith+date, 3000 steps, 3 seeds | arith .9141 / date .8037 | arith .6408 / date .7215 | arith .8855 / date .7615 | arith .0504 / date .7067 | arith +.2733 / date +.0822 / combined +.1777 |

Round16 committed outcome PASS (G1-G4 true; combined G2/G3 rule on frozen
1800-row eval, eval SHA `13e3d71f...`; collapse eff_rank 19.0853, energy
.8952). R14/R15 eval SHAs `70f08356...` / `613eb1f8...`. The mechanism
(sparse final-answer CE + predictor-MLP MSE to same-seed frozen dense-CE
teacher per-step hidden states + 0.1 SIGReg) is established only on
generated tasks with a ~1.3M-parameter model; no product behavior, natural
prompt, transfer, or product-tier claim exists yet. This round applies the
same mechanism to the existing frozen `skills_v24` train files as a simulated
product fallback; product code stays unchanged.

## Frozen source files / SHAs / schema

All primary-gate inputs are verified by SHA-256 before parsing; any mismatch
aborts loudly. Only these four files are opened during manifest/training/
primary evaluation:

| File | Rows | SHA-256 | Use |
| --- | ---: | --- | --- |
| `data/skills_v24/arith_train.jsonl` | 2400 | `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509` | train/dev/eval source |
| `data/skills_v24/date_train.jsonl` | 2400 | `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8` | train/dev/eval source |
| `data/skills_v24/manifest.json` | — | `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf` | pins the two source files |
| `data/chat_en_bpe8k.json` | — | `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339` | tokenizer (vocab 8193, `<mask>` id 8192) |

No `arith_holdout`, `date_holdout`, `arith_mix`, `date_mix`, `control_mix`,
`mix_manifest`, or `data/skills_v26/*` file is opened for the primary gate
(the holdout/mix files are removed in this worktree; the loader reads only
the two train keys from `manifest.json` and never opens holdout/mix files).
Secondary holdout50 reporting is disabled by default and non-gating.

Actual row schema (inspected read-only): each row has keys
`id`, `skill`, `prompt`, `answer`, `final`, `template`, `split` (no `check`
key). `parse_trace` derives check kind `integer` (arith) / `iso_date` (date)
and value from `skill` and `final`. Arith answers are
`"lhs; lhs. Answer: final"` with 2 steps (templates `a1`-`a8`); date answers
are `"Start <date>; <op> = <result>. Answer: <iso date>"` with 1 step
(templates `d1`-`d4`). Masking follows Round16 `parse_trace`: result after
the last `=` replaced by `<mask>`; in later arith steps every standalone
occurrence of the previous result in the lhs is replaced by `<mask>`; gold
steps are used only as dense/teacher labels; final target tokens are
`tokenize(final) + [EOS]`. All 4800 source rows parse cleanly.

## Frozen deterministic split

- Version: `skills_v24_train_stratified_applied_v1`, `SPLIT_SEED = 17`,
  70/15/15 per family/template.
- For each family/template, sort rows ascending by
  `sha256("skills_v24_train_stratified_applied_v1|17|{family}|{template}|{id}")`
  (id tiebreak); `n_eval = round(0.15*n)`, `n_dev = round(0.15*n)`,
  `n_train = n - n_eval - n_dev` using Python `round()` exactly as frozen in
  the proposal table; first `n_eval` -> eval, next `n_dev` -> dev, rest ->
  train.

| Family | Template | n | train | dev | eval |
| --- | --- | ---: | ---: | ---: | ---: |
| arith | a1 | 309 | 217 | 46 | 46 |
| arith | a2 | 322 | 226 | 48 | 48 |
| arith | a3 | 307 | 215 | 46 | 46 |
| arith | a4 | 288 | 202 | 43 | 43 |
| arith | a5 | 295 | 207 | 44 | 44 |
| arith | a6 | 290 | 202 | 44 | 44 |
| arith | a7 | 297 | 207 | 45 | 45 |
| arith | a8 | 292 | 204 | 44 | 44 |
| **arith total** | | **2400** | **1680** | **360** | **360** |
| date | d1 | 1003 | 703 | 150 | 150 |
| date | d2 | 1014 | 710 | 152 | 152 |
| date | d3 | 192 | 134 | 29 | 29 |
| date | d4 | 191 | 133 | 29 | 29 |
| **date total** | | **2400** | **1680** | **360** | **360** |
| **combined** | | **4800** | **3360** | **720** | **720** |

Split audit frozen in the manifest: normalized prompt overlap 0, id overlap
0, jaccard 0.0, every template present in every split with the exact counts
above (`expected_template_counts_matched` all true), source rows unmodified.
Dev is train-derived and used only for non-gating diagnostics/pilot; frozen
eval (720 rows) is scored once per pre-registered run and never tuned on.

Token-length audit (frozen in manifest, all splits):
- arith: max prompt 41, max masked step 7, max gold step 9, max final 4
  tokens with EOS, max token-LM stream 62.
- date: max prompt 33, max masked step 18, max gold step 24, max final 9
  tokens with EOS, max token-LM stream 62.
`max_seq=128` and `max_answer_tokens=12` fit both families with margin; no
truncation/filtering.

## Frozen eval manifest and script hashes

- Manifest: `research/jepa_applied_round1_eval_manifest.json`, file SHA-256
  `aa30e93c863333f4fd1930af0d6d1134ce5e40455a73c11eda42f278f2a69dc2`.
- Canonical eval tensor SHA-256 (over all 720 frozen eval rows: ids, prompts,
  answers, finals, checks, prompt/step masked/gold/result ids and values,
  final ids; payload version 1): `1d54792e24df5cfad3b76d8d9faf52b39de85275878b5ed67c08a626162e1624`
  (differs from R14/R15/R16).
- Manifest generation is deterministic: `--freeze-eval` run twice produced
  byte-identical manifests. Every run records `eval_sha256` and
  `eval_manifest_sha256`; aggregate rejects any mismatch.
- Frozen script SHA-256:
  - `research/jepa_applied_round1_skill_fallback.py`
    `7ae6abc4819f0a8240b0f71d78dba8a71400f19654845c7ce93bde467f79bed6`
  - `research/jepa_applied_round1_aggregate.py`
    `561b50c5ae25a781e805628ad2c568c369c3124827e30ae34d8524748aa57f0b`
  - `research/jepa_applied_round1_product_eval.py`
    `3b1fab0e32b9f41f52a32a5f5dd885f388c53b300b20e38b33ebd05d025d3540`
  - `tests/test_jepa_applied_round1_contracts.py`
    `54c7bd7ace120e7b4c88d34aae7379a11f2cfafde7469b1a00e2f24cdb269f45`

## Models / frozen hyperparameters

All 4 models use the Round14-16 architecture/classes unchanged (same
parameter counts, masking, decoding). Common config for seeds 0,1,2:

```
steps=2500, batch=64, dim=96, heads=4, layers=2, ff=256, hidden=256,
dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3,
warmup_steps=100, min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0,
ema_decay=.99, sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher,
tie_embeddings=true, train_sampling=all_families (32 arith + 32 date per
batch, date_sample_fraction=.5), schedule=warmup_cosine, eval_batch=64,
seeds=0,1,2, one local RTX 3050 job at a time.
```

`steps=2500` is the proposal's proposed frozen config (dev-pilot grid
1500/2500/3500; no GPU dev pilot was run in preparation scope, so the
proposal default 2500 is frozen here; no frozen-eval tuning). Optional
dev-only diagnostic runs (`--diagnostic`, `diagnostic: true`,
`frozen_eval: false`) may be used before final runs as smoke/learnability
checks only; they are not gate evidence and cannot change the frozen config
or gates. If the dense anchor clearly fails on dev, record NO-GO/INCONCLUSIVE
without opening frozen eval.

1. `rolece_dense` (1,290,752 params): dense per-step result-token CE anchor +
   teacher. After training saves per-step rollout hidden states for **train
   examples only** (never dev/eval) to
   `<art>/teacher_latents_applied_r1_s{seed}.pt`; run JSON records
   `saved_train_latents_sha256`.
2. `rolejepa_final` (1,340,256 params): final-answer token CE only +
   predictor MLP `jepa_predictor(h_t)` MSE to the same-seed frozen dense
   teacher per-step hidden states (all valid steps, detached) ×
   `jepa_weight=2.0` + `sigreg_weight=0.1 * sigreg(h_t)`; loads the matching
   teacher-latents file with `--teacher-latents`; run JSON records
   `teacher_latents_sha256`. The 49,504-param predictor is training-only and
   unused by inference.
3. `rolece_final` (1,290,752 params): identical architecture; final-answer CE
   only, no JEPA/SIGReg.
4. `tokenlm` (973,280 params): matched causal token transformer over prompt +
   masked step stream; final-answer CE only.

Teacher-latent provenance: aggregate verifies for each seed that non-empty
`saved_train_latents_sha256` (`rolece_dense`) equals
`teacher_latents_sha256` (`rolejepa_final`), and that dense did not load /
JEPA did not save latents. `--save-model` is also used for `rolejepa_final`
and `rolece_final` (`<art>/model_{model}_s{seed}.pt`) so product eval can
load the actual checkpoints for CPU latency; if a checkpoint is missing,
product eval records that it used seeded architecture for latency only.

## Product reference SHAs at freeze (base `03f0681c`)

No `src/atomzero/*` or product file is modified on this branch. Actual
worktree SHAs at freeze (the proposal's reference table matched a different
newer main working tree snapshot; these are the pinned actual values for this
branch):

- `src/atomzero/skill_tools.py`
  `9c6cc04fd3a1ad999d9b62f673e4d84ad907e90c4a83b67dd135b4c42045a534`
- `src/atomzero/accepted_tools.py`
  `150dee91d1abb305cf7ba718db8432d8ff810c744afa9b5a570400ecd41360d6`
- `src/atomzero/chat_server.py`
  `a18b36ddd5de21f4402be5133208d43c2f329331dfbf1cb6c4adde67b84dc7e4`
- `src/atomzero/instruction_verifier.py`
  `974d3e342bca7f95cf6cf4876131722551da408403da12de6929ae514637b643`
- `src/atomzero/verifier_pipeline.py`
  `70af56146dae2352e2891bfae4eb57a5e2f911a71dc8a86e702549a4955658f1`
- `src/atomzero/doc_memory.py`
  `b65f95f3fd1daf3cf48ea0d08d2ba3a52b4d22ef6fcb07a49260dcd7780b4194`
- `src/atomzero/jepa.py`
  `1c27d57a50608fca8f01371c6df9e9337d10a777ab91675455768a67d47f5161`
- `src/atomzero/jepa_rerank.py`
  `dec2760013386621d6f3b0e058a56eb6a59c630eeadc3332f93f161b4471e0cd`
- `research/eval_skill_trace.py`
  `86e1055ba77fdb84d1399166edb2d3d67c58bd50c0cded1629f55b7b2b9fc80a`
- `research/skill_v24_router.py`
  `b26f680389f21286caa366743006667c0c63a324d037337083044776cf0f78fe`

Verified in this worktree: `parse_exact_skill` and `route_accepted_tool`
handle 0/2400 arith_train and 0/2400 date_train prompts (0/720 frozen eval
rows); all 4800 train prompts route to their family; `matrix_report()` passes
29/29 (actual worktree matrix size 29, not the proposal's 24).

## Simulated product path

`research/jepa_applied_round1_product_eval.py` is a read-only simulation (no
product wiring):
1. Deterministic tools first: `route_accepted_tool(prompt)` then
   `parse_exact_skill(prompt)`; if handled, return deterministic answer
   unchanged and never invoke fallback.
2. Router gate: only `route(prompt) in {"arith","date"}` may invoke the
   learned fallback; base/safety/format prompts invoke it 0 times.
3. Learned fallback: prompt-only masked step skeleton (verified equal to
   `parse_trace` masked steps on all frozen eval rows), greedy decode max 12
   tokens, strict `extract_final` + integer/valid-ISO-date shape validation;
   invalid/empty/None -> return `None` (existing model path).
Primary product metrics on frozen 720-row eval (360/family, 3-seed mean):
`fallback_exact` (strict exact on deterministic-unhandled rows; all 720 are
unhandled), `verifier_pass_rate`/`extraction_rate`, `fallback_rate`.
Latency protocol: CPU default, warmup 20, then all 720 eval prompts;
per-prompt wall time for deterministic tool path, `rolece_final`,
`rolejepa_final`; median/p95 and `rolejepa_final` vs `rolece_final` delta.
Non-interference: router matrix all pass, deterministic probes unchanged,
base/safety/format fallback invocations 0. Optional secondary holdout50
report hook (`--secondary-holdout50`) is disabled by default and non-gating;
run only after primary PASS, never for the primary gate.

## Pre-registered gates and decision bands

All gates apply to the frozen 720-row eval (360/family), 3-seed mean unless
noted. Any SHA/config/leak/integrity mismatch invalidates the run -> NO-GO.

- **G0 integrity/leakage:** source file SHAs match table; split counts/quotas
  match; train/dev/eval normalized prompt/id overlap 0; eval manifest file SHA
  and canonical eval SHA match every run; no holdout/mix file opened during
  manifest/training/primary eval; teacher-latent SHA equality per seed; frozen
  config identical across arms/seeds; per-family row counts/templates
  consistent. False -> NO-GO/invalid.
- **G1 dense anchor learns:** `rolece_dense` exact **>= .50 per family** and
  extraction **>= .95 per family**.
- **G2 JEPA-specific gain (primary):** `rolejepa_final - rolece_final` exact
  **>= .10 per family**, **or** combined rule: combined mean gap **>= .10**
  and each family gap **>= -.02**. Ceiling rule: if `rolece_final` family mean
  **>= .90**, that family's G2 is uninformative -> NO-GO/INCONCLUSIVE; no
  eval tuning. If both families ceiling -> NO-GO.
- **G3 vs token LM:** `rolejepa_final - tokenlm` exact **>= .10 per family**,
  **or** combined gap **>= .10** with each family gap **>= 0**.
- **G4 health + product safety:** `rolejepa_final` collapse
  `effective_rank >= 3.0`, `energy_fraction >= .05`, extraction **>= .95 per
  family**; product eval non-interference passes (deterministic tools
  unchanged, router matrix all pass, fallback invoked 0 times on
  base/safety/format probes, 720 eval rows deterministic-unhandled and routed
  to their family); CPU latency median **<= 50 ms** and p95 **<= 150 ms** for
  the tiny executor (`rolece_final` and `rolejepa_final`), and
  `rolejepa_final` vs `rolece_final` median/p95 delta **<= 5%** per seed.

**Outcome rule:** **PASS** if G0-G4 all true and product eval
`product_checks.all_ok` true (non-interference + latency); **PARTIAL** if
G0+G1+G2 true but G3 or G4 fails (not product-wiring eligible; record and
stop); **NO-GO** otherwise (including anchor failure, ceiling, leakage,
collapse, latency/product-safety failure). Results are committed regardless
of outcome; no frozen-eval tuning. A PASS only justifies opening a separate
product-wiring branch and running its release/retention gate; it is not a
product/capability claim by itself. No product code changes on this branch.

## Frozen run order / commands

Run from worktree `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_wt`
(branch `research/jepa-applied-round1`), one GPU job at a time, artifacts in
`C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_artifacts`
(`<art>` below; create it first). No final runs have been launched at freeze.

1. `rolece_dense` seeds 0,1,2 first with `--save-train-latents
   <art>/teacher_latents_applied_r1_s{s}.pt --out
   <art>/run_rolece_dense_s{s}.json` (must finish before rolejepa_final same
   seed).
2. `rolejepa_final` seeds 0,1,2 with `--jepa-target teacher --jepa-weight 2.0
   --teacher-latents <art>/teacher_latents_applied_r1_s{s}.pt --save-model
   <art>/model_rolejepa_final_s{s}.pt --out
   <art>/run_rolejepa_final_s{s}.json`.
3. `rolece_final` seeds 0,1,2 with `--save-model
   <art>/model_rolece_final_s{s}.pt --out <art>/run_rolece_final_s{s}.json`.
4. `tokenlm` seeds 0,1,2 with `--out <art>/run_tokenlm_s{s}.json`.

Common args:
`--steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256
--dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3
--warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0
--ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher
--data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json
--device cuda --log-every 500`.

Example commands (seed 0; repeat for s=0,1,2):

```powershell
python research/jepa_applied_round1_skill_fallback.py --model rolece_dense --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --save-train-latents <art>/teacher_latents_applied_r1_s0.pt --out <art>/run_rolece_dense_s0.json

python research/jepa_applied_round1_skill_fallback.py --model rolejepa_final --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --teacher-latents <art>/teacher_latents_applied_r1_s0.pt --save-model <art>/model_rolejepa_final_s0.pt --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --out <art>/run_rolejepa_final_s0.json

python research/jepa_applied_round1_skill_fallback.py --model rolece_final --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --save-model <art>/model_rolece_final_s0.pt --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --out <art>/run_rolece_final_s0.json

python research/jepa_applied_round1_skill_fallback.py --model tokenlm --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --out <art>/run_tokenlm_s0.json
```

Aggregate and product eval (after all 12 runs):

```powershell
python research/jepa_applied_round1_aggregate.py --artifacts <art> --out research/results/jepa_applied_round1_summary.json
python research/jepa_applied_round1_product_eval.py --artifacts <art> --out <art>/product_eval.json --device cpu
```

Optional secondary holdout50 report (only after primary PASS; non-gating,
disabled by default; not run for primary gate):
`python research/jepa_applied_round1_product_eval.py --artifacts <art> --out
<art>/product_eval_secondary_holdout50.json --device cpu --skip-latency
--secondary-holdout50` (requires holdout files with verified manifest SHAs;
never tune on it).

After runs only: commit `research/results/jepa_applied_round1_summary.json`,
`docs/JEPA_APPLIED_ROUND1.md` with exact outcome/gates/hashes/counts/seconds/
failed runs, and keep product eval JSON in temp artifacts. Do not edit
`src/atomzero/*`, product defaults, README, or `docs/JEPA.md` on this branch.

## Preparation verification (before any final run)

- `python -m pytest tests/test_jepa_applied_round1_contracts.py -q`: 9 passed
  (source SHA verification, deterministic split counts/disjointness, manifest
  determinism/tamper rejection, parse_trace masking/prompt-only skeleton,
  model shapes/masking/causality/collapse, teacher-latent save/load SHA,
  diagnostic CPU smoke, aggregate config/SHA/gate rejection, dispatcher
  non-interference/strict validation, product-eval primary path with
  secondary hook disabled).
- `python -m pytest tests/test_jepa.py -q`: 36 passed.
- `--freeze-eval` deterministic reproduction: two runs byte-identical
  manifest SHA `aa30e93c...`; `--help` works for all three scripts.
- No final training run and no frozen-eval accuracy evaluation was run in
  preparation; `research/results/jepa_applied_round1_summary.json` and
  `docs/JEPA_APPLIED_ROUND1.md` are not created until after final runs.
