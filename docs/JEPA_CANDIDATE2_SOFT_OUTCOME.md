# Candidate #2: Soft Outcome-Distribution JEPA (experimental, unfrozen)

**Date:** 2026-12-27  
**Branch:** `research/jepa-candidate2-soft-outcome`  
**Worktree:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_candidate2_wt`  
**Base:** `59c287c9` (`research/jepa-redesign`: postmortem + OLR-JEPA Round15 core)  
**Status:** **Experimental / unfrozen.** No training, GPU, Lium, or E12 evaluation was
launched for this candidate; no frozen Round14/Round15 file or artifact was
modified. This is the documented fallback candidate #2 from
`docs/JEPA_POSTMORTEM_AND_REDESIGN.md` §5, prepared in advance on its own
branch. **A fresh evaluation split, a frozen preregistration, and a fresh seed
set are required before any GPU or capability claim.**

---

## 1. Why this candidate exists (diagnosis -> mechanism)

Round14 (`rolejepa_final` vs `rolece_final`) closed **NO-GO** on fresh E10 with
arithmetic gap `+.0812` (`< .10`) and date gap `+.1867`. The postmortem traced
that to the formulation:

| Round14 diagnosis (postmortem) | Candidate #2 mechanism |
|---|---|
| The "JEPA" loss is same-step same-input **hidden-state MSE** to the frozen dense teacher's full `h_t^T`; there is no future target and no outcome semantics. | Replace the MSE target with the dense teacher's **per-step result-token outcome distribution** at every valid step/result position. The student's existing predictor maps `h_t` to an outcome state, and the shared result decoder/tied readout emits a full-vocab distribution matched to the teacher. |
| Full `h_t^T` mixes context/task directions; the learned predictor absorbs student/teacher coordinate differences. | The target is only the **teacher's result-token logits** (what the dense teacher actually decodes as the step result). Matching it cannot be satisfied by copying context-laden hidden directions; it directly supervises output-token probabilities. |
| Arithmetic step 0 (the carried intermediate product) is only indirectly supervised; R14 splits equal hidden-state mass between step 0 and final step 1, which is partly redundant with final CE. | Every valid step's result tokens are supervised directly, including **arithmetic step 0's intermediate result** (e.g. `a*b`) and date's single step. There is no hidden-state term and no scalar non-final reweighting: the loss averages over all valid result-token positions (same granularity as the dense teacher's dense CE), so step 0 gets direct token-level supervision. |
| `rolece_final` arithmetic errors are **75.8% exact ±1 near-ties** (thin final readout margins). JEPA removed most ±1 errors but replaced them with digit errors; net gain only ~+.07-.08. | The target is a **probability distribution** (top-k teacher logits with temperature), including runner-up tokens near a tie, rather than a hard one-hot label. Matching the teacher's result-token distribution directly pushes the student's readout probabilities/margins on the exact tokens it will argmax at eval. The default temperature `1.0` matches the dense teacher's native calibrated result distribution; higher temperatures soften it. |
| Only `rolece_dense` has per-step result CE; it is the sole source of step-0 result supervision. | Teacher soft targets are generated **only by the frozen `rolece_dense` forward pass** (same seed/data as the student, eval + no-grad) and stored as frozen stop-grad files. |
| Full 8192-vocab logits per step/token would be ~5 GB of teacher targets per seed and a ~1M-param untied full-vocab head is undesirable. | Store only **top-k token ids + raw teacher logits per (step, result position)** (`k=16` default, configurable; e.g. **20.6 MB per seed**, 252× smaller than full float32 logits). Reuse the **existing 65,920-param predictor** and the tied readout/shared decoder, so there are **zero new parameters** vs Round14. |

This is a **logit/outcome-distribution distillation** JEPA: the predictive
latent is still `h_t` and the learned predictor `P(h_t)` is the outcome head,
but the supervised signal is the teacher's result distribution, not teacher
hidden coordinates.

---

## 2. Teacher target representation and exact sizes

### 2.1 Generation (teacher forward passes only)

For each training example `i` (the same frozen 23,360 rows: 3,360 original
train + 20,000 frozen Round5 train-only augmented rows) and each valid step
`t < L_i`:

1. Run the frozen same-seed `rolece_dense` teacher in `eval()` /
   `torch.no_grad()` on the masked step inputs to obtain `h_{i,t}^T`.
2. Run the teacher's own result decoder with the **same teacher-forced
   prefix** dense CE uses (`BOS`, then `result_ids[t][:p-1]` for position
   `p`):
   ```
   z^T_{i,t,p} = teacher.decode_logits(h_{i,t}^T, result_ids_{i,t})_p  in R^8193
   ```
3. Keep the top `K` entries by teacher logit:
   ```
   (a_{i,t,p,1..K}, z_{i,t,p,1..K}^T) = topk(z^T_{i,t,p}, K)
   ```
   `K = 16` default (`--outcome-topk`, configurable `1..8193`), logits stored
   **raw (unscaled)**; `--outcome-temperature` (default `1.0`) is stored in the
   file metadata and validated at load time.

Valid result positions `p` are the positions of `step_result_ids[t]` (tokenized
result plus EOS) — identical to the positions `rolece_dense` supervises in
dense CE. Gold result tokens are used only as the teacher-forced decoder prefix
and as the position mask, which is **no more than dense CE already uses**; no
student output, future step input, or extra label source enters the target.
The target file is derived only from teacher forward passes.

### 2.2 File format (`jepa_candidate2_soft_outcome_topk_v1`)

Saved with `torch.save` by `save_outcome_topk(...)` (run on
`--model rolece_dense --save-outcome-topk <path>`):

```python
{
  "format": "jepa_candidate2_soft_outcome_topk_v1",
  "round": "candidate2",
  "scheme": "jepa_candidate2_soft_outcome",
  "model": "rolece_dense",              # enforced: dense teacher only
  "split_version": "...",               # train split provenance (fb.SPLIT_VERSION)
  "split_seed": 17,
  "topk": 16,
  "temperature": 1.0,
  "vocab_size": 8193,
  "example_count": 23360,
  "step_outcome_count": 35040,
  "result_position_count": 158044,
  "example_ids_sha256": "...",          # sorted example-id digest
  "targets": {
    "<example_id>": {
      "topk_ids":    int32[S, P_max, K],   # descending teacher top-k ids
      "topk_logits": float32[S, P_max, K], # raw teacher logits
      "result_lengths": int32[S],          # valid positions per step (incl EOS)
    }, ...
  }
}
```

- Per-example `S` = number of steps (arith 2, date 1); `P_max` = max
  `len(step_result_ids[t])` over that example's steps (2..9 on this data).
  Padded positions are zero and ignored via `result_lengths`/`result_mask`.
- IDs are `int32` (`vocab 8193` fits), logits `float32`, so 8 bytes per stored
  top-k entry.
- Cross-run load/attach/collate checks (fail closed): exact format string,
  teacher model `rolece_dense`, vocab 8193, matching `topk` and `temperature`,
  optional matching `split_version`/`split_seed`, non-empty target dict,
  per-entry `(S,P,K)` shape, `result_lengths` in `[1,P]`, token ids in
  `[0,8193)`, finite logits, unique/descending top-k per position; attach also
  requires every example id, exact step count, and exact result lengths.
- `candidate2_collate_executor` pads to batch `(B, S_max, P_max, K)` with
  `int64` ids / `float32` logits; targets are all-or-none in a batch (partial
  presence raises); if none are attached the keys are omitted so the JEPA loss
  fails closed when required.

### 2.3 Exact target storage sizes (computed from the frozen 23,360-row train set)

Frozen train rows: 23,360 = 11,680 arith (2 steps) + 11,680 date (1 step) ->
**35,040 step outcomes**. Actual result-token positions across valid steps:
**158,044** (average 4.51 positions per step, including EOS; per-example
step-major padded positions 160,668). Raw tensor payload at 8 bytes/entry:

| Representation | Entries / bytes | Raw payload (per seed) | vs full vocab |
|---|---:|---:|---:|
| Top-k `K=16` (per-example padded storage) | 160,668 × 16 × 8 | **20,565,504 B = 20.57 MB** | **252× smaller** |
| Top-k `K=32` (per-example padded storage) | 160,668 × 32 × 8 | **41,131,008 B = 41.13 MB** | **126× smaller** |
| Unpadded top-k `K=16` (positions only) | 158,044 × 16 × 8 | 20,229,632 B = 20.23 MB | 256× smaller |
| Full float32 logits every valid position | 158,044 × 8193 × 4 | 5,179,417,968 B = 5.18 GB | 1× |

`torch.save` zip/pickle metadata overhead is small (target dict keys and 3
small tensors per row); approximate file size is ~21 MB for `K=16` (~41 MB for
`K=32`) per teacher seed. **Round16 audit correction (measured):** the raw
padded tensor payload is 20.57 MB/seed, but actual `torch.save` target files
are ~**41.45 MB per seed** (~**207 MB over 5 seeds**) due to storage framing;
Round16 budgets use the measured 41.45 MB/seed figure. Teacher saving requires
one extra dense-teacher train-set pass (chunk size 64, no-grad): a forward
through rollout + dense result decode, comparable to one extra dense-CE
evaluation over the train rows.

---

## 3. Objective, student head, and exact parameter counts

### 3.1 Student outcome head (no new parameters)

`rolejepa_final` is built via the frozen Round1 executor exactly as in Round14
(`jepa_target="soft_outcome"` switches the declared mode; Round1 is built in
`teacher` mode to obtain the validated 2-layer non-residual predictor):

```
s_{i,t} = P(h_{i,t})          # P = existing jepa_predictor MLP (65,920 params)
ell_{i,t,p} = decode_logits(s_{i,t}, result_ids_{i,t})_p  in R^8193
```

`decode_logits` is the student's existing shared result decoder (`dec_cell`,
`dec_ln`) + tied readout (`encoder.tok.weight`), using the same BOS /
teacher-forced result prefix as dense CE. There is **no new parameter**, no new
full-vocab head, and no predictor/rollout expansion. (If embeddings were
untied, Round1 would add a `readout` linear and the exact-param guard fails
closed, as in Round14.)

### 3.2 Loss formulas

For each valid `(i,t,p)` with `t < L_i` and `p` a valid result-token position:

```
q_{i,t,p} = softmax(z^T_{i,t,p,1..K} / tau)          # renormalized top-k teacher
p_{i,t,p} = softmax(ell_{i,t,p} / tau)               # full 8193-vocab student
l_{i,t,p} = tau^2 * CE(q || p)
          = tau^2 * [ logsumexp(ell / tau)
                      - sum_j q_j * ell_{a_j} / tau ]
L_outcome = mean_{valid (i,t,p)} l_{i,t,p}
total     = CE_final + 2.0 * L_outcome + 0.1 * SIGReg(h_valid)
```

- `q` is the teacher distribution restricted to and renormalized over its
  top-k support; the student distribution `p` is normalized over the full
  8193 vocabulary, so the gradient includes suppression of non-top-k tail
  tokens as a proper cross-entropy/KL distillation. `H(q)` is a constant, so
  minimizing `CE(q||p)` equals minimizing `KL(q||p)`.
- `tau=1.0`, `K=16` defaults. `tau>1` softens both teacher target and student
  logits; `tau^2` keeps gradients on the standard KD scale. At `K=1, tau=1`
  this reduces to hard-token CE on the teacher's argmax; at `K=8193, tau=1` it
  is exact cross-entropy to the teacher's full result distribution.
- **Step allocation:** the mean is over valid result-token positions across all
  valid steps (matching dense CE's per-token mean), not per hidden-state step.
  Arithmetic row step 0 (`p = a*b` intermediate result) and step 1 are both
  directly supervised; date's single step is directly supervised. Padded steps
  and padded result positions are excluded by `valid_steps` and
  `result_mask`. No new tunable step coefficient is introduced.
- **Stop-grad/frozen:** targets are loaded from the frozen file; the loss
  detaches teacher logits and gathers top-k ids as constants; `save_outcome_topk`
  runs under `eval()` + `torch.no_grad()`. Only `rolejepa_final` has
  `use_latent=True` and receives `L_outcome`; `rolece_dense` (dense per-step
  CE), `rolece_final` (final CE), and `tokenlm` are byte-for-byte the frozen
  Round14 recipes and need no outcome targets.

### 3.3 Exact parameter counts (designated recipe: 32,000 steps, batch 64, dim 128)

| Model | Parameters | Delta vs R14 | Notes |
|---|---:|---:|---|
| `rolejepa_final` (candidate #2) | **1,791,872** | **0** | 1,725,952 shared + 65,920 existing predictor used as outcome head |
| `rolece_final` | 1,725,952 | 0 | unchanged control |
| `rolece_dense` | 1,725,952 | 0 | unchanged teacher/control |
| `tokenlm` | 1,330,304 | 0 | unchanged control |
| (reference) Round15 OLR-JEPA `rolejepa_final` | 1,858,560 | +66,688 | candidate #2 adds no rollout/role params |

Recipe constants preserved: `steps=32000`, `batch=64`, `dim=128`, heads 4,
layers 2, ff 256, hidden 256, dec_hidden 256, max_seq 128, lr 2e-3 cosine
(warmup 100, min ratio .05), weight decay .01, grad clip 1.0,
`jepa_weight=2.0`, `sigreg_weight=0.1`, 50% date/50% arith sampling, same
frozen Round5 augmentation manifest (`f107c02a...`, 23,360 train rows).
Proposed fresh protocol (**not frozen**): seeds **40–44**, fresh split version
`skills_v24_applied_candidate2_eval_v1` / split seed **20261235** (E12).
CLI guards fail closed on seed outside 40–44, model outside `fb.MODELS`,
`jepa_target != "soft_outcome"`, residual predictor flag, `jepa_weight != 2.0`,
`sigreg_weight != 0.1`, `outcome_topk` outside `1..8193`, non-finite/`<=0`
temperature, `rolejepa_final` without `--teacher-outcome-topk`, or
`--save-outcome-topk` on a non-`rolece_dense` model.

Draft commands (not run here):

```powershell
# dense teacher target generation (same seed/data; trains rolece_dense,
# saves its top-k outcome target file)
python research/jepa_candidate2_skill_fallback.py --model rolece_dense --seed 40 `
  --save-model teacher_dense_s40.pt --save-outcome-topk outcome_topk_s40.pt
# student with soft outcome-distribution loss
python research/jepa_candidate2_skill_fallback.py --model rolejepa_final --seed 40 `
  --teacher-outcome-topk outcome_topk_s40.pt --save-model rolejepa_s40.pt `
  --out rolejepa_s40.json
```

---

## 4. Safeguards and CPU contract evidence

- **Stop-grad / frozen:** teacher files are created in eval/no-grad and loaded
  detached; helper detaches teacher logits; tests verify target `.grad is None`
  while predictor/decoder/readout receive nonzero gradients, and that saving
  restores model train mode with zero parameter grads.
- **Fail-closed missing/wrong-shape data:** file loader validates metadata,
  target tensors, vocabulary bounds, finite logits, descending/unique top-k,
  and result lengths; attach validates all ids and per-example step/result
  lengths before mutating examples; collate rejects partial target batches;
  loss requires matching mode, target keys, `(B,S,P,K)` shape vs rollout/result
  dims, matching `outcome_topk_k`, positive temperature, and non-empty valid
  result mask. Controls work without target keys and are tested identical to
  `fb.compute_loss` (`dense_ce=False/True`).
- **No gold-label leakage beyond dense teacher:** targets come only from
  teacher forward passes using the same masked steps and teacher-forced result
  prefix as dense CE; no student output or future input is used.
- **CPU contract tests** (`research/jepa_candidate2_skill_fallback.py`,
  `tests/test_jepa_candidate2_contracts.py`):
  `python -m pytest -q tests/test_jepa_candidate2_contracts.py` ->
  **11 passed**. Coverage: constants/param/config guards, model structure and
  param counts, top-k soft-CE formula equivalence (`K=1`, `K=V`, temperature,
  exact gradient/top-k masking), loss formula equivalence and stop-grad,
  single-step vs multi-step step-0/step-1 gradients and padding invariance,
  teacher save/attach/collate round-trip (provenance against manual teacher
  `decode_logits` top-k), invalid/missing/wrong-shape/corrupt-file guards,
  controls-unchanged equivalence, hooks patch/restore (incl. exception), and
  a 2-step CPU `train_model` smoke (1,791,872 params, finite losses).
- Existing frozen contract tests in the same worktree: Round15 contracts
  **11 passed**; Round14 contracts **15/16 passed** with one pre-existing
  Windows checkout CRLF raw-SHA mismatch in
  `test_e10_manifest_file_shas_and_counts` (the postmortem notes the same
  local normalization issue; no frozen file was changed).

---

## 5. How this differs from Round15 OLR-JEPA

| Dimension | Round15 OLR-JEPA (primary) | Candidate #2 soft outcome (fallback) |
|---|---|---|
| Teacher target | 128-d decoder query state `u_t^T` after BOS (continuous outcome latent) | Per-step result-token top-k logits/ids + valid positions (discrete outcome distribution, `K=16`, temperature) |
| Prediction structure | Same-step latent alignment `P(h_t)->u_t^T` **plus** cross-step latent rollout `R^(j-t)(h_t)->u_j^T` for `t<j` without future step inputs | Same-step direct outcome-distribution prediction at every valid step/result position; **no cross-step rollout** |
| Student head | Predictor MLP (+ separate rollout MLP + role embeddings) in latent space | Existing predictor MLP -> shared student decoder/tied readout -> full-vocab result logits |
| Objective | `L_same + 1.0 * L_roll` latent MSE + CE + SIGReg | `L_outcome` top-k softened CE + CE + SIGReg (no latent MSE; no new scalar coeff) |
| Step-0 arithmetic supervision | Step-0 own latent + rollout to final latent | Direct token-level result distribution for step 0 (and step 1) |
| New params vs R14 | +65,920 rollout + 768 role embed = **+66,688** (total 1,858,560) | **0** (total 1,791,872; reuses predictor/decoder/readout) |
| Target file size (23,360 train rows) | ~35,040 step latents × 128 × 4 B ≈ ~17.9 MB raw/seed | ~**20.57 MB** raw/seed at `K=16` (~41.1 MB at `K=32`) |
| Extra training compute | Cheap latent MLP MSE + rollout; no vocab decode for JEPA term | Additional full-vocab decoder forward/backward over valid step result positions (comparable in spirit to dense teacher CE decode; heavier than R14 latent MSE) |
| Core falsification | Latent rollout predictor under-supervises step 0 / absorbs geometry | Top-k distribution target too close to dense process supervision, or shared predictor/decoder still fails to transport step-0 carry / margins; teacher ceiling |

Candidate #2 is **not** a future-latent predictor in the latent-rollout sense;
it is the strongest direct step-level outcome supervision option that still
uses the latent predictor as the head. If Round15 fails on arithmetic but OLR
mechanism diagnostics remain promising, candidate #2 tests whether the
semantics of the target (result distribution vs outcome latent) is the limiter.
The two could later be combined (distribution target + cross-step rollout), but
that would be a new candidate/round requiring its own prereg.

---

## 6. Risks and honest limitations

1. **Top-k truncation/renormalization:** teacher tail mass outside `K=16` is
   dropped and the top-k distribution renormalized. For these near-deterministic
   numeric result tokens this is likely small (teacher dense CE is tiny), but
   uncertain/high-entropy positions could be distorted. `K=32` is available;
   a tail-mass bucket could be added later.
2. **Temperature/degenerate target:** at `tau=1.0` the dense teacher's result
   distribution may be almost one-hot after 32k steps, making candidate #2
   closer to hard dense process supervision (postmortem candidate #6) than to
   soft distillation. The soft margin signal lives in the top-k runner-up
   logits; `tau>1` can expose more of it, but that is a new hyperparameter and
   must be frozen in advance, not tuned on consumed E10/E11.
3. **Teacher ceiling / same-capacity imitation:** the dense teacher is the same
   architecture/data as the student and only ~.70 arithmetic exact, so targets
   may encode teacher errors/idiosyncrasies; direct distillation could inherit
   them. It also uses teacher-forced gold result prefixes at training (same as
   dense CE), not free-running student prefixes; eval remains final-answer
   generation from `h_final`.
4. **Head/eval path gap:** step-0/step-1 outcome values are decoded from
   `P(h_t)` through the decoder, while eval decodes the final answer from
   `h_final` directly. Shared decoder/readout weights couple them, but the
   model could learn outcome predictions that do not improve the direct eval
   readout. If this happens, the follow-up is a direct-on-`h_t` decoder head or
   a latent-consistency/rollout blend (not tuned here).
5. **Compute/GPU memory:** each batch adds full-vocab decode logits for all
   valid step result positions (e.g. batch 64, up to ~9 result positions,
   8193 vocab -> tens of MB of logits per forward plus backward through the
   shared decoder). This is more expensive than R14 latent MSE and should be
   budgeted in the future prereg (teacher target saving is one additional
   dense-teacher train pass per seed).
6. **Frozen-lineage discipline:** candidate #2 has its own target format and
   mode string; it does not use Round15's outcome-latent files and must not
   reuse consumed E10/E11 for selection. Any future run needs a fresh split
   (proposed E12 seed 20261235), fresh seeds 40–44, pinned prereg with these
   exact constants, and the unchanged strict per-family gates/ceiling rule.
7. **No new params does not mean no capacity change in practice:** the predictor
   is reused in a different role (outcome-state head instead of teacher-hidden
   regressor); the shared decoder/readout now also trains on non-final step
   results, which changes optimization dynamics for controls unchanged but for
   `rolejepa_final` alone.

---

## 7. Falsifiable predictions (for a future frozen prereg on fresh E12)

These are prospective predictions, not results and not a capability claim.

- **Mechanism prediction:** if the R14 bottleneck is indirect outcome semantics
  rather than rollout, then direct soft step-0 result supervision should raise
  arithmetic more than Round14's `+.0812` and reduce both ±1 near-ties and
  wrong-digit errors; date should stay strongly positive because its single
  step is already directly supervised (no change in mechanism for date, maybe
  small readout-margin gain).
- **Quantitative target:** arithmetic paired gap (`rolejepa_final -
  rolece_final`) **+0.10 to +0.17** (point ~+.13), date **+0.14 to +0.20**
  (point ~+.17), on a fresh E12 split with seeds 40–44 and the unchanged strict
  per-family G2 `>= .10` + ceiling rule. Because mean step-0 result-token
  supervision is direct, near-tie error reduction should not be offset by the
  digit-error increase seen in R14 (logged diagnostic: arithmetic error-type
  decomposition and per-template exact, non-gating).
- **Falsifiable outcomes map:**
  - **Both families >= .10, health ok:** direct outcome-distribution supervision
    is supported on fresh data; candidate #2 becomes a candidate recipe (still
    research only; no product claim).
  - **Arithmetic still < .10 while date >= .10:** outcome-distribution
    distillation through the predictor/shared decoder is insufficient or
    teacher-forcing/eval path gap dominates; next move is direct-on-`h_t`
    decoder supervision or adding a frozen outcome-latent/rollout term.
  - **Arithmetic passes but date < .10:** the multi-token soft distribution or
    shared head disturbed the single-step date regularization; diagnose date
    logits/margins and consider step-role weighting or blending hidden-state
    regularization for single-step rows (new prereg, not post-hoc).
  - **Both <.10:** reject candidate #2 on E12; no post-hoc coefficient tuning.
- **Intermediate falsification diagnostics (logged, non-gating):** top-k
  teacher mass coverage (sum of top-k probabilities per position; if low,
  `K=32`/tail bucket justified prospectively); student vs teacher top-1
  agreement on step-0 intermediate results; predictor-to-final readout gap;
  ±1 error counts on arithmetic; train `jepa`/`ce`/`sigreg` parts.

---

## 8. Deliverables and scope in this worktree

Added locally on `research/jepa-candidate2-soft-outcome` (base `59c287c9`):

- `research/jepa_candidate2_skill_fallback.py` — opt-in experimental core:
  top-k teacher target generation/save/load/attach/collate, student outcome head
  hooks (`candidate2_build_model` reusing R14 predictor/decoder/readout),
  temperature-scaled top-k soft-CE (`topk_soft_ce`,
  `outcome_distribution_loss`, `candidate2_compute_loss`), R1 hook context
  manager, guarded config/CLI parser and draft main/run JSON (with SHA
  provenance, teacher-only save guard, fail-closed attach/load).
- `tests/test_jepa_candidate2_contracts.py` — 11 CPU contract tests (see §4;
  **11 passed**).
- `docs/JEPA_CANDIDATE2_SOFT_OUTCOME.md` — this document.

Scope boundaries: **local-only** branch/commit (no push), **no GPU/Lium
training**, no edits to `research/jepa_applied_round14_*` frozen files or the
active Round15 worktree (`...\jepa_applied_round15_wt`); only frozen helpers
Round1/Round14 modules are imported read-only. E10/E11 remain consumed; E12 is
proposed only and not generated/frozen here. No capability, product, ASI/RSI,
or Terminal-Bench claim follows from this document.
