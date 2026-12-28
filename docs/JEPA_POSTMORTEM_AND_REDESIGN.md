# JEPA Applied Postmortem and Round15 Redesign (OLR-JEPA)

**Date:** 2026-12-27  
**Branch:** `research/jepa-redesign`  
**Worktree:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_redesign_wt`  
**Base:** `agent/dev` (`f2f6c3a2`, Round14 storage receipt); frozen JEPA applied lineage `research/jepa-applied-round14` (`89061ddf`) merged into this branch so Round1/Round14 helpers and tests are present unchanged.  
**Scope:** analysis of Round14 and Rounds 1-14 (read-only on frozen artifacts), plus a concrete Round15 proposal and its core (unfrozen) implementation. No GPU/Lium training was launched and no frozen Round14 artifact was modified. E10 remains consumed.

---

## 1. Executive summary

Round14 closed **NO-GO** on fresh E10 even though `rolejepa_final` beat `rolece_final` on both family means (`arith .7895 vs .7083 = +.0812`; `date .9189 vs .7322 = +.1867`; combined `+.1339`). Across Rounds 7-14, `rolejepa_final` beat `rolece_final` in **16/16 family-mean comparisons** (and 22/26 individual seed-runs on arithmetic; pooled arithmetic gap `+.0714`, 95% CI `±.0318`, n=26). The latent objective has a real, consistent positive effect. The problem is that the arithmetic effect is **smaller than the preregistered `>= .10` strict per-family gate and only about half as large as the date effect**.

The audit below finds that this is not a coefficient-tuning failure. It is a **formulation failure**:

1. The applied "JEPA" loss is **not predictive**: student and dense teacher see the same fully masked step inputs; a jointly trained 2-layer MLP regresses the teacher's **same-step hidden state** `h_t^T`. There is no masked target, no future latent, no rollout, no online/EMA target. It is an offline hidden-state distillation regularizer.
2. Because the predictor is trained jointly and non-identity, it **absorbs student/teacher coordinate differences** (student-teacher cosine is only `.37/.57` at steps 0/1; predictor residual MSE `.014/.090`). Direct identity alignment (Round13) also failed arithmetic (`+.0842`), proving the target semantics, not just the predictor, is the limiter.
3. On 2-step arithmetic, the target is **not step-outcome-focused** and Round14 gave **equal loss mass to step 1** (final state, partly redundant with final CE) and step 0 (the masked carried-result bottleneck). Round8's `aux=1.0` doubled step 0 and passed on E4 (`+.1398`) but Round9 `aux=2.0` (`+.0435`) and Round14 `aux=0.0` (`+.0812`) show the scalar-weight axis is noisy and non-monotone.
4. R14's arithmetic gain is mostly a **readout-margin/regularization effect, not a carry-computation fix**: `rolece_final` makes 525/1800 arithmetic errors, of which **398 (75.8%) are exact ±1 off-by-one near-ties**; `rolejepa_final` makes only **3/379 (0.8%)** ±1 errors and instead makes digit errors (324/379). One-step date gets a full-state same-step target and gains `+.187`; two-step arithmetic splits it and gains `+.081`.
5. The gate sits **inside seed noise**: R14 arithmetic gap per seed is `[+.0111, +.0944, +.2223, +.1000, -.0222]`, sd `.0949`, 5-seed 95% CI `±.1179`. With a true gap of `.08`, a 5-seed experiment has only ~30% power to clear `.10`.

**Redesign (primary proposal): OLR-JEPA (Outcome-Latent Rollout JEPA).** Replace raw same-step hidden-state MSE with:
- a **stop-grad outcome-latent target** `u_t^T`, the frozen dense teacher's decoder query state after BOS at step `t` (the 128-d latent that emits the teacher's step-result token logits: intermediate product at arithmetic step 0, final answer at the final step, date answer at the date step);
- **same-step outcome alignment** at all valid steps plus a **cross-step latent rollout** `h_t -> ... -> u_j^T` over every ordered valid pair `t < j`, rolled by a separate 2-layer non-residual rollout MLP conditioned on horizon role embeddings, without consuming future step inputs.

This gives arithmetic step 0 two complementary outcome terms (its own step outcome plus prediction of the final outcome latent) and date step 0 its strong single-step outcome term, with no new tunable auxiliary coefficient. Proposed fresh seeds **35-39**, fresh E11 split seed **20261234**, unchanged strict per-family G2/gates. Target expected arithmetic gap **+.12 to +.16**, date **+.15 to +.20**.

---

## 2. Audit: what the applied JEPA actually trains

### 2.1 Methods and recipes (Round14, from frozen code/docs)

| Method | Params | Training loss | Receives latent loss? | Notes |
|---|---:|---|---|---|
| `rolece_dense` | 1,725,952 | Dense CE over result tokens at **every valid step** | No | Also produces teacher latents; same seed/data/pipeline as student |
| `rolejepa_final` | 1,791,872 (R14) | Final-answer CE + `2.0 * MSE(predictor(h_t), sg(teacher_h_t))` over valid steps + `0.1 * SIGReg(h_valid)` | Yes | Same-step teacher target, 2-layer non-residual predictor (65,920 params), `aux_nonfinal_weight=0.0` in R14 |
| `rolece_final` | 1,725,952 | Final-answer CE only (last valid step) | No | Matched control; identical init to dense for same seed, only CE differs |
| `tokenlm` | 1,330,304 | Token LM final CE | No | Weak arithmetic baseline |

Shared data/config (R14): **23,360 train rows** = 3,360 original `skills_v24` train rows + 20,000 frozen train-only augmented rows (10,000 arith + 10,000 date; `jepa_applied_round5_aug_manifest.json`). All models receive the same augmented data. 32,000 steps, batch 64 (50% date / 50% arith), dim 128, 2 transformer layers, hidden 256, lr 2e-3 cosine, seeds 30-34. E10: fresh 720 prompts (360 arith + 360 date), zero overlap with source/aug/legacy/E1-E9.

### 2.2 Architecture / task structure (why step 0 matters)

- `TokenEncoder` encodes prompt tokens and masked step tokens; `SkillLatentExecutor.rollout` runs a LayerNormed recurrent cell `h_t = LN(h_{t-1} + cell([h_{t-1}, u_t]))` where `u_t` is the encoded masked step token block. Final decoding uses only `h_{L-1}` (`decode_logits(h_final, final_ids)`).
- **Arithmetic rows have 2 masked steps**: step 0 is `a x b = [MASK]`; step 1 replaces the carried result with `[MASK]` in the lhs, e.g. `[MASK] - c = [MASK]`. The intermediate product `p = a*b` (or `b*c` in a3) appears nowhere in the step-1 input. **`h_0` must carry `p` to `h_1`.**
- **Date rows have 1 masked step**: `Start <date>; op` style; final answer is decoded from `h_0`. For date, dense CE and final CE are the same loss on the same single step; `rolece_dense` and `rolece_final` are identical trainings up to the unused latent flag/RNG-irrelevant modules.
- Teacher latents are produced by `rolece_dense` trained with the same seed and same augmented rows, in `eval()`/no-grad mode: `save_train_latents(model, base_train, ...)` saves `hs[row, :steps]` for every train row (all 23,360). The teacher is thus **same-capacity, same-data, offline, frozen**, capped at the dense-CE solution.

### 2.3 Exact Round14 latent objective

For valid steps `t < lengths[i]`, `m_t = mean_dim MSE(predictor(h_{i,t}), teacher_h_{i,t})`. Round14 sets `jepa_aux_nonfinal_weight=0.0`, so:

```
jepa_r14 = sum_{valid t} m_t / N_valid_steps
         = mean over all valid steps of same-step hidden-state MSE
total     = CE_final + 2.0 * jepa_r14 + 0.1 * SIGReg(h_valid)
```

Both arith steps thus carry equal JEPA mass; step 1's target is a hidden state from a model trained on the same final-answer CE target (`rolece_dense` and `rolejepa_final` share final CE at the last step). Date has one step, so the single target is directly the state that decodes the answer.

---

## 3. Quantitative postmortem: why the arithmetic gap stays below .10

### 3.1 History across applied rounds (all fresh consumed evals)

| Round | Single change vs Round8 baseline | Seeds | `rolejepa` arith | `rolece_final` arith | Arith gap | `rolejepa` date | `rolece_final` date | Date gap | Outcome |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| R6 | `jepa_target=teacher_next` (shift step 0 to next teacher step) | 6-8 | .7139 | .7278 | **-.0139** | .8185 | .6315 | +.1870 | NO-GO |
| R7 | `aux_nonfinal_weight 0` (same-step teacher baseline) | 9-11 | .7722 | .6444 | +.1278 | .8806 | .7528 | +.1278 | PASS |
| R8 | `aux_nonfinal_weight 1.0` (step 0 double mass) | 12-14 | .8028 | .6630 | +.1398 | .8870 | .6343 | +.2528 | PASS |
| R9 | `aux_nonfinal_weight 2.0` | 15-17 | .7944 | .7509 | +.0435 | .8231 | .6046 | +.2185 | NO-GO |
| R10 | 3-layer predictor (131,712 params) | 18-20 | .7491 | .7213 | +.0278 | .8259 | .6593 | +.1667 | NO-GO |
| R11 | residual 2-layer predictor | 21-23 | .7963 | .7584 | +.0379 | .8204 | .6741 | +.1463 | NO-GO |
| R12 | `jepa_weight 3.0` | 24-26 | .7805 | .7583 | +.0222 | .9268 | .5935 | +.3333 | NO-GO |
| R13 | `teacher_direct` identity alignment, predictor removed | 27-29 | .7824 | .6982 | +.0842 | .8398 | .7842 | +.0556 | NO-GO |
| R14 | `aux_nonfinal_weight 1.0 -> 0.0` on R8 baseline | 30-34 | **.7895** | **.7083** | **+.0812** | **.9189** | **.7322** | **+.1867** | NO-GO |

- R7-R14 pooled per-seed paired gaps (n = 26): **arith `+.0714` (sd `.0788`, 95% CI `±.0318`); date `+.1860` (sd `.1035`, 95% CI `±.0418`)**.
- Every one of 16 round-family means is positive; 22/26 individual arithmetic seed-runs are positive.
- R9/R10/R11/R12 changes all stay on `rolejepa arith ~.75-.80` while `rolece_final arith` fluctuates `.70-.76` with seed; none robustly beats the ~`.07-.08` arithmetic margin.

### 3.2 Statistical power / gate noise

R14 paired arithmetic gaps per seed (rolejepa - rolece_final):
`+.0111` (s30), `+.0944` (s31), `+.2223` (s32), `+.1000` (s33), `-.0222` (s34).
Mean `+.0812`, sample sd `.0949`, SE `.0425`, 5-seed 95% CI half-width `2.776 * .0425 = .1179` (contains `.10`; one seed is negative). Date gaps per seed: `+.2444, +.1444, +.2194, +.0972, +.2278`, mean `+.1867`, sd `.0630`, CI half `.0782`.

Approximate probability that a 5-seed mean clears `>= .10` (normal approximation, ignoring the date gate) is only ~0.23-0.32 if the true gap is `.08` (sd `.06-.095`), and ~0.68-0.77 if true gap is `.12`. So:
- R14's NO-GO is the **statistically expected** outcome if the current formulation's true arithmetic effect is ~`.07-.08`.
- Passing Round15 requires a **real mechanism improvement** raising the true arithmetic gap to at least ~`.12` (so a 5-seed draw has ~70% power), not another scalar tweak around `.08`.

### 3.3 Where the effect lives: per template and error decomposition (R14, frozen artifacts read-only)

Per-template mean exact across 5 seeds:

| Template | rolejepa | rolece_final | rolece_dense | gap (jepa - ce) |
|---|---:|---:|---:|---:|
| a1 | .904 | .770 | .813 | +.135 |
| a2 | .821 | .650 | .688 | +.171 |
| a3 | .496 | .348 | .391 | +.148 |
| a4 | .842 | .791 | .777 | +.051 |
| a5 | .764 | .768 | .632 | -.005 |
| a6 | .836 | .791 | .777 | +.045 |
| a7 | .813 | .809 | .764 | +.004 |
| a8 | .845 | .759 | .718 | +.086 |
| d1 | .917 | .740 | .703 | +.177 |
| d2 | .914 | .722 | .707 | +.192 |
| d3 | .945 | .710 | .772 | +.234 |
| d4 | .924 | .766 | .779 | +.159 |

- Arithmetic gain is concentrated in a2/a3/a1 (+.135 to +.171) and essentially **zero on a5/a7**; evenly positive only on date. `a3` (`a + b*c`, two multi-digit operations where the intermediate product is `b*c`) is the hardest template for all methods (both models fail 42.6% of the time).
- Matched-pair contingency on R14 arithmetic (1800 pairs): both correct 1105 (61.4%), **jepa-only 316 (17.6%), ce-only 170 (9.4%)**, both wrong 209 (11.6%). Date (1800 pairs): both correct 1258 (69.9%), jepa-only 396 (22.0%), ce-only 60 (3.3%), both wrong 86 (4.8%) — JEPA's date advantage is broad, not a control-specific artifact.

Error-type decomposition on R14 arithmetic (1800 eval rows per method, 5 seeds × 360):

| Error category | rolejepa_final | rolece_final | rolece_dense |
|---|---:|---:|---:|
| Total arithmetic errors | 379 (21.1%) | 525 (29.2%) | 551 (30.6%) |
| Exact ±1 off-by-one (`abs(out-final)==1`) | **3 (0.8% of errors)** | **398 (75.8% of errors)** | 3 (0.5%) |
| Same-length digit error (not ±1) | 324 | 121 | 462 |
| Off-by-10 | 31 | 1 | 47 |
| Other / copied operand / non-int / equals intermediate | 21 | 5 | 39 |

Key reading: `rolece_final` is mostly **correct to ±1 but loses argmax on borderline last-digit tokens**. For example, seed30 failing row `applied-round14-eval-arith-0017` expects `190` but decodes `191`; at the final digit the model's top logits are `'1' 24.15` vs `'0' 24.10` (a 0.05 nat near-tie). `rolejepa_final` almost eliminates ±1 near-ties (3 total) but makes more digit errors (_a wrong digit by ±2/±4/±10 etc._); the net is +146 fewer errors = `+.0811` accuracy over 1800 rows. This is a **regularization / readout-margin effect**, not a step-0 carry capability leap.

### 3.4 Mechanism diagnostics on frozen R14 checkpoints (analysis-side, not gate evidence)

Read-only probes on E10 arithmetic rows and a 800-row stratified train sample, averaged over seeds 30-34:

- **Teacher alignment residual is large and unequal across steps.** Predictor MSE per dim on E10 arith: step 0 `.0140`, step 1 `.0896` (**6.4× larger on the final step**), while student-teacher raw cosine is only `.370` (step 0) / `.574` (step 1). The predictor does substantial coordinate transformation, not identity alignment; the final-step target is the one the predictor fits worst, consistent with final-step MSE fighting final CE.
- **Intermediate step is decodable by the teacher, not by the student decoder.** Using each model's own greedy decoder from `h_0`: dense teacher decodes the intermediate product **99.0%** (it was trained with dense step-0 CE), `rolejepa_final` only **9.7%**, `rolece_final` **2.4%**. The JEPA predictor maps student latent into teacher coordinates, but the student's shared decoder is never trained to read step-0 outcome coordinates. The latent alignment pressure is therefore indirect for the intermediate result.
- **All models nearly saturate training CE; eval gap is not optimization failure.** Final train CE (seed 30-34): `rolejepa_final` `.001-.026` (mean `.008`), with `jepa` `.029-.047`, `sigreg` `.008-.009`; `rolece_dense` `.002-.009`; `rolece_final` `.057-.074` (6-8× higher). Because rolece_final's residual CE is still .06, its final logits have thin margins -> ±1 near-ties; JEPA's latent term acts as a continuous regularizer closing part of that gap. R5's longer training (16k->32k steps) similarly raised `rolece_final` arith `.641 -> .733`, directly showing the gap is partly a control-optimization/margin effect.
- **Hidden-state probes show all models encode the answer approximately** (MLP probe from `h_1` to final numeric value, train->E10: MAE `rolece_final 4.72`, `rolejepa 10.22`, `rolece_dense 15.76`), yet greedy exact is `.708/.789/.694`; the exact-match metric is dominated by digit-token readout near-ties, not by missing magnitude information.
- **Predictor sum / target structure**: The teacher's raw `h_t^T` contains both task-result and context/token-specific directions. Only a low-dimensional outcome subspace (the decoder query state `u_t^T`) is actually trained to emit the step result; MSE on full `h_t^T` spends capacity matching context directions that do not help the student readout.

### 3.5 Root causes of the shrinking arithmetic gap (synthesis)

1. **Non-predictive same-step distillation target.** The objective never predicts an unobserved future latent; it copies a frozen same-input teacher hidden state through a learned adapter. On date (1 step) this is a full-strength direct outcome-state regularizer (+.1867). On arith (2 steps) it is diluted.
2. **Wrong thing predicted at the bottleneck.** Full hidden state `h_t^T` mixes context and result; the task-critical carried intermediate product is only a subspace. The student's own decoder never reads step-0 outcome states (9.7% greedy intermediate decode vs 99% teacher), and the predictor absorbs student-teacher coordinate differences (cosine .37/.57).
3. **Step allocation without semantics.** Round14 gives step 0 and step 1 equal JEPA mass; step 1's target is largely redundant with final CE; step 0 (the masked carry leg) gets only half the signal. Earlier aux-weight changes only scale the same flawed target and are non-monotone/noisy (R7 +.128, R8 +.140, R9 +.044, R14 +.081).
4. **Frozen same-capacity teacher ceiling/noise.** The teacher is a same-architecture dense-CE model on the same data (arith .694, date .716). It cannot supply step-outcome information beyond its own solution; MSE alignment partly imitates teacher idiosyncrasies. Student beats dense teacher by only +.096 arith vs +.203 date.
5. **The gain that exists is margin/calibration, not carry.** 75.8% of `rolece_final` errors are ±1 near-ties; JEPA removes them but adds digit errors. Net arith effect ~+.071 (pooled R7-R14), below the .10 gate; with 5 seeds the 95% CI half-width is ~.118.
6. **Not a ceiling trigger under the frozen rule** (`rolece_final` means .7083/.7322 << .90), but `rolejepa_final` date is at .919 and arith control can still improve with longer training; an numerator/denominator squeezing effect is possible if future controls train longer, so the redesign must raise `rolejepa_final` itself on intermediate carry, not rely on control weakness.

---

## 4. Round15 design requirements

A successful redesign must:
- predict a **future/outcome latent** from the non-final state before future masked inputs, not just match same-step hidden states;
- use a **result-aligned target** that exposes the intermediate step outcome directly (so step 0 is supervised as a result, not as context-contaminated hidden state);
- preserve the single-step date gain (which comes from strong outcome alignment on the single date step);
- force improvement on **arithmetic** (especially a3/a5/a7 and near-tie margins) by raising `rolejepa_final` accuracy, not by changing controls or gate thresholds;
- avoid another scalar coefficient tune; freeze one coherent new objective/model bundle;
- keep strict per-family G2 `>= .10` and ceiling rule unchanged, on a fresh E11 split and fresh seeds.

---

## 5. Candidate formulations (ranked)

| Rank | Candidate | What it predicts | Mechanism / expected effect | Pros | Risks / reasons not primary |
|---:|---|---|---|---|---|
| **1 (primary)** | **OLR-JEPA: outcome-latent same-step + cross-step latent rollout** | `u_t^T` = frozen dense teacher decoder query state after BOS at each valid step; plus rolled `h_t -> u_j^T` for all valid `t < j` via separate 2-layer rollout MLP + role embeddings | Directly supervises step-0 **result** latent and forces `h_0` to predict final outcome latent before step-1 input; date keeps strong single-step outcome term. Expected arith `+.12 to +.16`, date `+.15 to +.20` | Directly fixes diagnosis (target semantics + future rollout + step balance); compact (same 128-d latent, no vocab softmax); controls/params mostly unchanged; unit-testable | Outcome latent is tied to teacher's decoder/readout geometry; predictor/rollout are still learned adapters; must run fresh E11/frozen gate to prove |
| 2 | **Soft outcome-distribution JEPA (policy/logit distillation)** | Teacher per-step result-token logits / probability distribution; student learned head predicts distribution from `h_t` (KL/MSE on logits or top-k) | Strongest direct step-level outcome supervision; likely larger arith gain; preserves date | Very direct, near dense-CE process supervision without changing data | Full vocab 8192 logits/head adds ~1M params and compute; further from latent-MSE JEPA; heavier to implement/test; fallback if #1 under-delivers |
| 3 | **EMA-target online JEPA + future rollout** | EMA of student encoder/cell generates target latents (stop-grad); predictor rolls future latents | Classic JEPA/BYOL-style removes offline teacher; can be combined with rollout | Removes offline teacher dependency; representation stays in student basin | EMA target of a final-CE-only student has **no intermediate result supervision** (dense teacher is the only source of step-0 solution); EMA decay sensitive; high collapse/variance risk in 32k steps |
| 4 | **Adaptive/variance-weighted non-final hidden-state alignment on current target** | Existing teacher `h_t^T` MSE, but weight step/rows by per-step uncertainty or learned adaptive weight | Fixes step-0 dilution without changing target; smallest code change | Easy; low risk | Still full hidden-state target and no future prediction; scalar-weight axis already non-monotone (R8/R9/R14); expected arith maybe `+.08-.11`, insufficiently distinct |
| 5 | **Looped test-time latent refinement / extra recurrent cell steps** | Extra latent cell iterations at train/test, potentially with JEPA consistency across loops | Adds computation/capacity for carry arithmetic; can combine later | Structural; may raise ceiling on a3 | Changes inference cost/protocol and effective params; not a JEPA objective fix; confounds latency/product constraints; keep as orthogonal future work |
| 6 | **Direct dense non-final CE / process supervision (teacher anchor)** | Hard gold intermediate result tokens with CE at step 0 (or teacher soft labels) | Near-certain arith gain (equals dense supervision + final CE) | Simple, strong expected effect | Not JEPA (uses dense labels; essentially `rolece_dense` with final weighting); useful upper-bound reference rather than JEPA redesign |

**Why OLR-JEPA is primary:** it directly removes the three diagnosed defects (raw same-step hidden target, final-step dilution/no future prediction, indirect step-0 supervision) while keeping the validated single-step date mechanism, the same compact latent dimension, and the same training budget. It is one frozen formulation bundle (new target + rollout head), not a scalar retune; fallback #2 is documented if it fails arith.

---

## 6. Round15 primary proposal: OLR-JEPA

### 6.1 Frozen single formulation change (vs Round14 baseline)

Base recipe: Round14 recipe (`rolece_final`/`rolece_dense`/`tokenlm` unchanged; `rolejepa_final` training config identical: steps=32000, batch=64, dim=128, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256, max_seq=128, max_answer_tokens=12, lr=2e-3, warmup=100, min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99, tied embeddings, date_sample_fraction=.5, same frozen Round5 augmentation manifest, `jepa_weight=2.0`, `sigreg_weight=0.1`).

Replace the `rolejepa_final` latent branch only with:

1. **Outcome-latent target `u_t^T` (stop-grad).** The same-seed frozen dense teacher (`rolece_dense`) saves, alongside `teacher_latents` (kept for provenance/compat), per-step outcome latents:
   ```
   u_t^T = dec_ln^T(h_t^T + dec_cell^T([h_t^T, tok^T(BOS)]))
   ```
   i.e. the teacher decoder query state after BOS, equal to the first-token state used by `SkillLatentExecutor.decode_logits`. This is the 128-d latent that produces the teacher's step-result logits under tied readout. Saved per training example (valid steps only) and detached during training. No gradient through the target.
2. **Same-step outcome alignment `L_same`** for all valid steps `(i,t)`:
   ```
   role_{i,t} = 1 if t == L_i - 1 else 0
   L_same = mean_{valid (i,t)} mean_dim MSE(
                P(h_{i,t} + e[role_{i,t}]), sg(u_{i,t}^T))
   ```
   `P` is the retained 2-layer non-residual predictor MLP (65,920 params). `e` is a learned role-embedding table (zero-initialized; see below).
3. **Cross-step latent rollout `L_roll`** for every ordered pair of valid steps `t < j < L_i`:
   ```
   z_t^(0) = h_{i,t}
   z_t^(d) = R(z_t^(d-1) + e[2 + min(d-1, K-1)]),  d = 1..(j-t)
   L_roll = mean_{valid (i,t<j)} mean_dim MSE(z_t^(j-t), sg(u_{i,j}^T))
   K = 4 (max rollout horizon embedding bucket)
   ```
   `R` is a separate 2-layer non-residual rollout MLP (128->256->GELU->128; 65,920 params). For 2-step arithmetic, `L_roll` adds the single ordered pair `(0 -> 1)`: `h_0` must predict the teacher's final outcome latent `u_1^T` **before consuming step-1 tokens**. For 1-step date rows no ordered pair exists, so `L_roll = 0`.
4. **Objective (no tunable auxiliary coefficient):**
   ```
   jepa_15 = L_same + 1.0 * L_roll
   loss    = CE_final + 2.0 * jepa_15 + 0.1 * SIGReg(h_valid)
   ```
   Arithmetic step 0 receives `L_same` (its own intermediate outcome) + `L_roll` (final outcome rollout), step 1 receives `L_same` (final outcome); date step 0 receives `L_same` (date outcome). Controls use the same final-answer/dense/token CE as Round14 and receive no latent loss or new parameters.

**Why not EMA teacher now?** The dense-CE teacher is the only model with step-0 result supervision; an EMA of the final-CE student has no intermediate result signal. Frozen offline dense teacher + stop-grad is already stable and avoids EMA collapse/variance risk. (EMA target + rollout is candidate #3 for a later round if OLR-JEPA needs less offline dependence.)

### 6.2 Model / parameter changes

- `rolejepa_final` total trainable parameters: **1,858,560** = 1,725,952 (shared encoder/cell/decoder) + 65,920 (`jepa_predictor`) + 65,920 (`jepa_rollout`) + 768 (`jepa_role_embed`, shape `(2+4, 128)`, zero-init).
- `rolece_final` 1,725,952; `rolece_dense` 1,725,952; `tokenlm` 1,330,304 (all unchanged).
- `jepa_target` string `outcome_rollout`; no residual predictor; 2-layer non-residual predictors both.
- New CLI flags (implemented in `research/jepa_applied_round15_skill_fallback.py`): `--teacher-outcome-latents <path>` (required for `rolejepa_final`), `--save-outcome-latents <path>` (run on `rolece_dense` alongside `--save-train-latents`), `--jepa-target outcome_rollout`, `--jepa-rollout-weight 1.0` (guard fixed at 1.0), `--jepa-weight 2.0`, `--sigreg-weight 0.1`, `--seed 35..39`. Missing outcome latents/wrong dim/mode fail closed.
- Eval driver per seed `s in 35..39`:
  1. `rolece_dense --seed s --save-train-latents teacher_latents_s<s>.pt --save-outcome-latents teacher_outcome_latents_s<s>.pt --save-model ...`
  2. `rolejepa_final --seed s --teacher-latents teacher_latents_s<s>.pt --teacher-outcome-latents teacher_outcome_latents_s<s>.pt ...`
  3. `rolece_final`, 4. `tokenlm` unchanged.

### 6.3 Frozen evaluation protocol (proposed, not yet frozen)

- **Fresh split E11:** `skills_v24_applied_round15_eval_v1`, split seed **20261234**, 360 arith + 360 date = 720 unique prompts, template quotas identical to E10 (a1-a8/d1-d4), zero prompt/id overlap with source train/dev/eval, frozen aug rows, legacy eval, and E1-E10 prompt-hash references; deterministic routing audit 0/720 handled, 0/720 route mismatches.
- **Fresh training seeds:** **35, 36, 37, 38, 39**; 4 methods × 5 seeds = **20 runs**, one attempt, no seed dropping/adding, no E11 tuning, no reruns after scoring, E11 consumed once.
- **Gates unchanged from Round14 (fail-closed):**
  - **G0** integrity/leakage: all 20 runs complete, config/params/seed/latent/outcome hashes valid, manifest/source/aug/E11 SHAs pinned, zero overlaps.
  - **G1** dense anchor: `rolece_dense` exact `>= .50` per family AND extraction `>= .95` per family.
  - **G2 strict per-family:** mean `rolejepa_final - rolece_final >= .10` **separately** on arithmetic and date; combined-only never passes. **Ceiling rule:** G2 fails if `rolece_final` family mean `>= .90` on either family (not triggered in R14; observe it prospectively).
  - **G3** vs token LM: `rolejepa_final - tokenlm >= .10` per family, or combined gap `>= .10` with each family gap `>= 0`.
  - **G4** health: `rolejepa_final` collapse effective_rank `>= 3.0`, energy_fraction `>= .05`, extraction `>= .95` per family.
  - Outcome: PASS iff G0-G4 all true; PARTIAL if G0+G1+G2 true; otherwise NO-GO.
- **Logged diagnostics (non-gating):** per-template exact, ±1 vs digit error counts on arith, final train CE, `jepa_same`/`jepa_rollout` parts, per-seed paired gaps. No post-hoc gate changes.

### 6.4 Expected mechanism and falsifiable predictions

- **Mechanism:** `L_same` on `u_t^T` aligns the student state with the teacher's **result-emitting subspace** rather than context-laden hidden state; `L_roll (h_0 -> u_1^T)` forces the carried intermediate result to be usable for predicting the final outcome latent before step 1; arithmetic step 0 now receives two outcome terms and date keeps its strong single-step outcome term. This should reduce arithmetic digit/carry errors (especially a3/a5/a7) and raise the final-step margin, while retaining date.
- **Quantitative expectation:** arithmetic gap (rolejepa - rolece_final) **+.12 to +.16** (point estimate +.13; up from R14 +.0812); date gap **+.15 to +.20** (point +.17; R14 +.1867). With true arith gap .13 and sd .06-.095, 5-seed power to clear `.10` is ~0.7-0.85.
- **Falsifiable outcome map:**
  - **PASS strict G2 on E11 (both families >= .10, health ok):** formulation mechanism supported on a fresh split; consolidate recipe; still no product claim without separate product gate.
  - **Arith <.10 but date >= .10 (same failure mode):** outcome-latent target through predictors is insufficient; next round should move to candidate #2 (soft result-distribution/logit JEPA) or direct dense outcome head; analyze E11 per-template/error types (a3, ±1 vs digit) to choose.
  - **Date <.10 despite arith passing:** outcome target disturbed the single-step regularization; inspect `L_same` residual and date templates; consider retaining hidden-state term for single-step/date or blending with EMA target.
  - **Both <.10:** reject OLR-JEPA; E11 consumed; no post-hoc tuning.

### 6.5 Risks / honest notes

- The outcome latent is defined in the teacher's decoder geometry; aligning through learned predictors may still under-supervise step 0 if the predictor/rollout absorb the mapping. Mitigation: rollout forces `h_0` to predict `u_1^T` without future tokens; if it underperforms, candidate #2 (soft distribution target) directly ties student logits to outcomes.
- `L_roll` is only exercised on 2-step arithmetic pairs in the current `skills_v24` data; it is implemented generally for `t < j` and tested on 3-step synthetic batches for future traces.
- Adding 65,920 rollout params raises `rolejepa_final` to 1,858,560 (R10's 3-layer predictor also failed at similar param gain, but that was still same-step hidden-state MSE — this changes the target and adds future rollout, not just depth).
- R14 `rolejepa_final` date `.9189` is close to saturation; date has little headroom to improve but large margin over `rolece_final`; arith is the binding gate.
- Analysis diagnostics on E10 are explanatory only (E10 consumed; no E10 tuning or reuse for selection).

---

## 7. Implementation status in this worktree

Implemented and committed locally (branch `research/jepa-redesign`, no push, no GPU training):

- `docs/JEPA_POSTMORTEM_AND_REDESIGN.md` (this document).
- `research/jepa_applied_round15_skill_fallback.py` — proposed OLR-JEPA core:
  - `step_outcome_latents` / `save_outcome_latents` / `attach_outcome_latents` (frozen dense-teacher outcome latents, stop-grad saved files);
  - `round15_collate_executor` (padded `outcome_latents`, zeros when absent);
  - `round15_build_model` (adds `jepa_rollout` MLP + zero-init `jepa_role_embed`; enforces params 1,858,560 / predictor 65,920 / rollout 65,920 / role 768, non-residual 2-layer, target `outcome_rollout`);
  - `_rollout_outcome_loss` and `round15_compute_loss` (exact OLR-JEPA objective, masked-step handling, date single-step rollout=0, stop-grad targets, parts logging `ce`, `jepa`, `jepa_same`, `jepa_rollout`, `sigreg`);
  - `round15_r1_hooks`, `config_from_args`, CLI parser, optional generic eval-manifest path and run JSON.
- `tests/test_jepa_applied_round15_contracts.py` — 11 CPU contract tests: constants/fresh protocol, config/seed/coefficient guards, params/structure, outcome-latent formula equals decoder first query state/readout logits, manual multi-step rollout loss equivalence and gradient detachment, date/no-rollout/padding invariance, missing/wrong-dim/mode guards, collation padding, save/attach round-trip/missing guard, hook patch/restore, and a 2-step `train_model` CPU smoke.

**Tests run:** `python -m pytest -q tests/test_jepa_applied_round15_contracts.py` -> **11 passed**; `python -m pytest -q tests/test_jepa_applied_round14_contracts.py` -> **16 passed** (frozen Round14 files untouched; manifest normalized locally only for raw-SHA test, restored before commit).

**Still to do before any Round15 claim (not part of this task):**
1. Build fresh E11 generator/verifier (`research/jepa_applied_round15_eval.py`, manifest/prompt hashes) with E10 reference pin and confirm byte-identical regeneration + zero overlaps.
2. Write frozen prereg (`docs/JEPA_APPLIED_ROUND15_PREREG.md`) pinning source SHAs, E11 pins, seeds 35-39, params, exact OLR-JEPA spec, gates, run/budget rules and commands.
3. Write `research/jepa_applied_round15_aggregate.py` (same strict G2/ceiling/G0-G4 + outcome-latent provenance checks) and contract tests for pins.
4. Freeze, then run 20 runs on one RTX 4090 pod (cost/time comparable to R14: ~140 min for 20 runs; note extra teacher outcome latent save pass adds a little time) and record results honestly; no GPU/Lium training was launched here.

---

## 8. Honesty and frozen scope

- E10 is consumed; no E10 tuning, selection, or retraining was performed. Diagnostic probes read frozen R14 checkpoints/artifacts read-only for postmortem explanation only.
- No frozen Round14 artifact was modified; the Round14 branch was merged into this worktree branch only to supply the frozen JEPA applied lineage (agent/dev had docs but not the research scripts); Round14 files remain byte-identical in git.
- No product wiring, capability/ASI claim, or release claim follows from this proposal. Round15 is a preregistered research test on a fresh E11 split with the unchanged strict per-family gate.
