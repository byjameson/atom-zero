# JEPA Round19 Design Proposal — LM-Latent-JEPA: Next-Latent Dynamics on Atom Zero Pretraining

**Status:** **DESIGN PROPOSAL — NOT FROZEN, NOT RUN, NO RESULT.** No training,
Lium pod, or frozen-eval scoring was launched for this document. This is a
research design and preregistration-style proposal produced read-only against
main; the only local compute used was a light RTX 3050 timing/parameter sanity
probe on random tokens (Section 9, Appendix A). It is not a capability, release,
ASI/RSI, or Terminal-Bench claim.

- **Date:** 2026-12-29
- **Branch:** `research/jepa-new-direction`
- **Worktree:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_newdirection_wt`
- **Base:** `agent/dev` commit `93e12a83` (main left untouched; existing JEPA
  docs, branches, worktrees, and artifacts untouched)
- **Proposal:** **LM-Latent-JEPA (LLJ)** — a NextLat-style next-latent dynamics
  objective added as a **training-only auxiliary loss** to the Atom Zero causal
  LM pretraining objective on the confirmed Modern+Muon 63M backbone (local
  13.8M pilot first; fresh-seed 63M confirmation on Lium only if the local
  pilot passes). Secondary candidates: Block-JEPA (EMA target + SIGReg on
  pooled block latents) and a standalone StepJEPA-style latent-reasoning branch.
- **Companion design data:** `research/jepa_newdirection_slices_preview.json`
  (preview of fresh held-out corpus slices fetched/verified during design; not
  a frozen manifest).

---

## 1. Executive summary

**Recommended direction: LM-Latent-JEPA (LLJ).** Add a lightweight latent
next-state prediction loss to the Atom Zero LM's normal next-token
cross-entropy during pretraining:

```
h_t        = final normalized hidden state of the Atom Zero LM at position t
pred_{t+1} = h_t + MLP(LayerNorm([h_t ; e(x_{t+1})]))     # e = existing tied token embedding
L_latent   = SmoothL1(pred_{t+1}, stopgrad(h_{t+1}))      # masked at document/EOS boundaries
L_total    = CE(next token) + lambda * L_latent          # optional + beta * SIGReg(pred)
```

The head is **training-only** (dropped at inference; the LM graph, state dict,
and logits are unchanged), has **<1% trainable parameter overhead** at hidden
width `d/4` (63M: +483,456 = +0.767%; 13.8M pilot: +121,920 = +0.884%), and
requires no extra forward pass because `h_{t+1}` comes from the same causal
forward already used by next-token prediction. The hypothesis: forcing `h_t` to
be sufficient to update to `h_{t+1}` given only the next token acts as a
belief-state/compression objective and improves the LM's held-out NLL and
cross-domain transfer on real pretraining data.

**Why this is qualitatively new for this program.** All JEPA applied Rounds
1–18 (and the R9–R14 loop that the 2026-12-26 strategy decision stopped) ran a
~1.3–1.8M-parameter synthetic `skills_v24` arithmetic/date executor on consumed
E1–E14 splits. The only real-text JEPA probes in `docs/JEPA.md` were tiny
(~0.6M) sentence-window models on `docs/*.md`; no JEPA objective has ever been
trained on the actual Atom Zero causal-LM pretraining corpus/backbone, and the
63M Modern+Muon line has never been touched by a JEPA objective. LLJ changes
domain (real 1GB pretraining corpus), architecture scale (Atom Zero 63M Modern
block + Muon), target mechanism (self-supervised future hidden state with
stop-gradient instead of an offline same-capacity dense teacher), and
evaluation (standard frozen LM NLL + fresh unseen-domain slices from the full
6B-token corpus, not the synthetic skill harness).

**Staged path to avoid wasted GPU money:**

| Stage | Where | Scale / budget | Purpose | Advance rule |
|---|---|---|---|---|
| **0 — Local pilot** | Local RTX 3050 6GB | 13.8M Modern+Muon, 50M tokens/run, 3 arms × 3 seeds = 9 runs, ~5–6 h total, $0 | Validate mechanics, limits, latent health, and directional paired NLL signal on dev slice D0 | S0-G0/G1/G2 (Section 5.6): health + mean Δ_D0 ≤ −0.005 nats, ≥2/3 seeds negative, primary beats permuted control. Fail → record local NO-GO, do not rent. |
| **1 — 63M confirmation** | Lium 1× RTX 4090 (Lium only after S0 pass; not run here) | 63M Modern+Muon, 400,031,744 tokens/run, 4 arms × 3 fresh seeds = 12 runs, ~13 GPU-h ≈ **$3.8–4.2** at $0.30/h; TTL 18 h, cap $6 | Frozen paired confirmation on E0 + 6 fresh unseen-domain slices | G0/G1 + T1–T4 (Section 5.7). PASS → optional pretraining flag + next architecture loop; PARTIAL/NO-GO → record and stop; no frozen-eval tuning |

The local pilot delivers real paired signal on the RTX 3050 with no paid
compute, and only a positive pilot triggers the ~$4 Lium confirmation. If the
local pilot is negative, that is itself a useful falsification at 13.8M/50M and
no Lium money is spent.

**Most important honest risk.** NextLat reports strong results at **1.3B
parameters / 100B tokens** on reasoning/planning plus preserved (mixed, not
uniformly improved) LM perplexity/downstream accuracy (`arXiv:2511.05963v7`,
Table 3). A JEPA audit (`arXiv:2605.15394`) finds decoder-visible gains often
stay inside seed noise, and an analysis (`arXiv:2609.36227`) shows one-step
next-latent regression identifies only a conditional mean, not a roll-out world
model. LLJ may be NLL-neutral at 63M/400M or fail transfer. The design is
built to falsify that cheaply and to avoid claiming "world model" from a
one-step objective.

---

## 2. Audit of the existing JEPA program (what exists, what died, what is consumed)

### 2.1 Timeline and outcomes

| Phase / round | Setup | Outcome | Key numbers / reason |
|---|---|---|---|
| Spike (`docs/JEPA.md`, R6–R16 pre-applied) | Synthetic mod-8 ring, affine maps, recurrent cells, tiny text/code probes | Mixed; architectural confound found | Recurrent cell, not JEPA objective, drove depth generalization at 1.7M; at 30M latent cell beat token cell; next-sentence retrieval on code 0.998 vs LM 0.074; EMA target best single mechanism in some probes; halting head gain matched by token-LM control. No real pretraining LM. |
| Pre-applied R10/R11 | Fixed-depth synthetic mod-8 `RoleLatentModel` (~89k) | **PASS** (synthetic) | Oracle state-code targets; not real tokens/product. |
| Pre-applied R12–R16 | Real BPE-token generated arith, then multi-family arith+date (`skills_v24`-style generator) | R12 NO-GO, R13 NO-GO, R14/R15/R16 **PASS** on synthetic generated data | R14 arith +.2322; R15 +.2419; R16 arith +.2733/date +.0822 (combined rule). These used a dense same-seed teacher hidden-state target (`rolece_dense`) and tiny 1.3M models; not the E1–E14 applied gates. |
| Applied R1–R5 (`docs/JEPA_APPLIED_*`) | `skills_v24` frozen split; 1.3M skill fallback | NO-GO / PARTIAL / failed gates | R1–R4 calibration/anchor issues; R5 longer training raised dense/control; all E1–E5 consumed. |
| Applied R6–R14 | 1.3–1.8M `SkillLatentExecutor`; 2-layer predictor MSE to frozen dense-teacher same-step hidden states + 0.1 SIGReg; fresh E6–E10 splits and seeds 6–34 | R7 PASS, R8 PASS; **R9–R14 NO-GO** (strict per-family gate) | Pooled R7–R14 arith gap +.0714 (95% CI ±.0318), date +.1860, 16/16 family means positive but arith below strict .10; R14 arith .7895 vs .7083 (+.0812), date .9189 vs .7322 (+.1867). Strategy decision 2026-12-26: stop same-harness fresh-split loop. |
| Applied R15 OLR-JEPA (E11, seeds 35–39) | Outcome-latent target + cross-step latent rollout | **NO-GO** | `rolejepa` arith .7561/date .8706 vs `rolece_final` .6828/.7428; gaps arith +.0733 (<.10), date +.1278; 4/5 arith seeds positive. |
| Applied R16 Candidate #2 (E12, seeds 40–44) | Soft outcome-distribution distillation (top-16 teacher logits, tau 1.0) | **NO-GO** | `rolejepa` arith .6855 vs `rolece_final` .7350 (gap −.0495), date .7406 vs .6950 (+.0456); root causes: same-capacity dense-teacher ceiling, teacher top-1 prob .994 made top-16 targets near-hard, lost the R14/R15 latent-MSE margin/calibration benefit (±1 errors rose). |
| Applied R17 (E13, seeds 50–59) | EMA solution-view JEPA (single/multi target, shuffled) | **NO-GO at G0** | `ema_multi_shuffled` predictor `p_V` effective rank mean 1.63 < 3.0 in 10/10 seeds; `ema_multi` descriptive arith .2620, target-view probe .0125 ("uninformative"). No tier scoring after fail-closed G0 stop. |
| Applied R18 FSV-JEPA (E14, seeds 60–69) | Frozen dense-teacher decoder-query outcome state on gold solution view vs masked view; six arms | **NO-GO** | Primary `sol_teacher` arith .55445 vs `ce_final` .71500 (gap −.16055; 95% CI [−.214, −.107]); T1e target-view ridge probe .0097 (fails .50; "target view uninformative", 10/10 seeds). `masked_teacher` descriptively stronger (.79473/.90667) but not primary. Post-run trunk-hash metadata repair only. |

### 2.2 Root causes / lessons that constrain Round19

1. **The applied "JEPA" was not predictive:** same-step hidden-state MSE to an
   offline same-capacity dense teacher (R7–R14, R18 masked view), masked-input
   teacher, or top-k soft outcome distillation (R16). No future latent; fixed
   teacher ceiling; predictor absorbed coordinate differences; gain mostly a
   readout-margin/calibration effect on ±1 near-ties.
2. **EMA/regularizer without predictive semantics is fragile:** R17 reported
   predictor-latent collapse (effective rank 1.63) and uninformative targets;
   R18 target probe failed T1e. Any new latent objective needs an explicit
   target-informativeness and collapse-health gate plus stop-gradient and NTP
   grounding.
3. **The synthetic gate sits inside seed noise:** R14 arithmetic per-seed gaps
   sd .0949 at 360 rows/family; 5-seed CI ±.118. Repeating 720-row synthetic
   splits cannot resolve a .08 effect; E1–E14 are consumed and the harness loop
   was explicitly stopped. A new branch must change domain, model, objective,
   and evaluation together.
4. **Anchor/ceiling/leak traps:** dense teacher anchor/ceiling (.90 rule),
   provenance metadata staleness (R18), aggregate gate bugs (R14), and data
   overlap all require fail-closed integrity contracts. Round19 adopts the
   `modernmuon_confirmation` fail-closed runner/aggregate discipline plus
   fresh-seed and fresh-slice SHA pins.

### 2.3 Existing code/assets reusable (and not reusable)

| Asset | Location | Reuse in Round19 |
|---|---|---|
| `StepEncoder`, `LatentPredictor`, `sigreg`, `ema_update`, `collapse_metrics`, `vicreg_terms`, `sadl_*` | `src/atomzero/jepa.py` (+ `tests/test_jepa.py`) | **Reuse as building blocks**: `sigreg` for optional arms/SIGReg-only control; `collapse_metrics` for T4; `ema_update` for H2 Block-JEPA. |
| Atom Zero LM + Modern block + Muon + Gated DeltaNet | `src/atomzero/transformer.py`, `muon.py`, `gated_deltanet.py`, `ttt_memory.py` | **Backbone**: 63M Modern+Muon confirmed baseline; hidden-state access must be added additively. |
| 63M pretrain trainer / runner / eval | `research/train_dense_lm.py`, `eval_pretrain.py`, `modernmuon_confirmation_{runner,schema,watch,aggregate}.py`, `modernmuon_confirmation_config.json` | **Pattern to clone**: frozen recipe, pins, CLI help check, checkpoint metadata, resume, watcher, fail-closed aggregate. Additive JEPA flags (default off) or sibling trainer; eval must stay trunk-only. |
| `research/jepa_text_probe.py`, `research/jepa_vs_lm.py` | tiny 0.6M sentence probes / toy arithmetic | Reference only; **not** a real Atom Zero LM JEPA integration. |
| `jepa_redesign_wt` (`59c287c9`) and `jepa_candidate2_wt` (`d99d70e5`) | OLR outcome-latent/rollout + soft outcome top-k helpers; synthetic skill harness only | **Not directly reusable for LM**: they target `SkillLatentExecutor` step/decoder geometry and frozen dense teachers. Reusable *ideas*: detached target files, masked-step handling, contract-test style, outcome/rollout loss structure. |
| JEPA applied runners/aggregates | `research/jepa_applied_round*_*.py` | **Do not reuse splits/eval/scripts for claims**; only patterns for fail-closed manifests/tests. |

**Key finding:** no real Atom Zero LM JEPA integration has ever been tested.
Every applied round scored the synthetic `skills_v24` arith/date executor; the
puny text probes in `docs/JEPA.md` used a separate sentence JEPA and a 2-layer
`TransformerLM` on markdown docs. `src/atomzero/transformer.py` has no JEPA
hook and `research/train_dense_lm.py` has no JEPA loss path.

### 2.4 Consumed-evidence registry (must never be rerun as new evidence)

| Consumed item | Values | Status |
|---|---|---|
| Applied JEPA eval splits E1–E14 + legacy Round5 eval | split seeds `20261225`–`20261237`; split versions `skills_v24_applied_*eval_v1`; legacy split seed 17 | **Consumed**; no reuse, no E15-renaming of same harness/fresh-split loop. |
| JEPA skill-harness model seeds | 0–69 across pre-applied R12–R16 and applied R1–R18 (R18 seeds 60–69) | **Consumed**. |
| 63M LM architecture seeds | `20261226` (modern screen), `20261227`–`20261229` (modern + modern_muon confirmation), plus architecture-screen seeds in `20261221`–`20261237` range | **Consumed** for those comparisons; do not reuse for a new claim. |
| Retired mechanisms | same-step dense-teacher hidden MSE; R15 OLR; R16 soft-outcome top-k; R17 EMA multi-target/shuffled; R18 FSV gold/masked teacher; looped transformer; TTT residual as primary; dense retrieval JEPA reranker | **Do not repeat** as Round19. |
| Frozen eval E0 (shard 1 tail 64 windows) | standard `eval_pretrain.py --windows 64` on shard 1 SHA `ee24177e…` | Not a consumed JEPA split; it is the program's standard held-out validation. Used in Round19 **paired with fresh seeds** plus fresh unseen-domain slices. Not tuned post hoc. |

**Fresh seed candidates for Round19** (must be re-verified unused across main
and all worktrees by a fail-closed script at freeze; scan on 2026-12-29 found
`20261221`–`20261237` in main research configs and no `20261251+` in scanned
worktree configs):
- Stage 0 local pilot: `20261251, 20261252, 20261253` (3 paired seeds).
- Stage 1 confirmation: `20261261, 20261262, 20261263` (3 fresh paired seeds).
- Slice manifest/reference: no RNG split seed; slices defined by deterministic
  corpus token ranges (Section 5.4).

---

## 3. Literature scan (checked 2026-12-29; actionable mechanisms only)

| Work | Mechanism that matters here | Open-source status | What we take / reject |
|---|---|---|---|
| **StepJEPA** — Elshabrawy, Utiyama, Aji, arXiv:2611.40377 (v1 Nov 30 2026; v3 Dec 9 2026) | One causal backbone in four masked roles (encoder, block-causal predictor, step decoder, answer readout); each logical step becomes K latent slots (K=2–3); next-step latent prediction with stop-gradient target + SIGReg on targets/predictions + decoder CE + halting + optional auxiliary CoT/self-rollouts; <1% extra params; 19M–1B; from-scratch 19M solves ProntoQA where CoT/latent-CoT fail; OOD depth generalization scaling with capacity; removing only `L_JEPA` collapses (e.g., 19M GSM8k 26.69→18.88 with λ_J=0). | **Not released as of paper v1/v3** (Appendix E: "plan to release code and models soon, pending internal approval"); no public repo found in search. | **H3 standalone branch**: reimplement minimal step-level mechanism in our own module if pursued. Do not assume official code. Paper claims are on step-segmented reasoning traces; not plain LM pretraining. |
| **LeJEPA** — Balestriero & LeCun, arXiv:2511.08544 | SIGReg: projected empirical characteristic function matched to isotropic Gaussian over random directions; replaces EMA/heuristics for anti-collapse; isotropic Gaussian embeddings. | **Open**: `github.com/galilai-group/lejepa`; community reproductions (`sigreg`, `sigreg-triton`). | Use existing `atomzero.jepa.sigreg`; include `latent_dyn_sigreg` variant / `sigreg_only` control. Do not assume SIGReg helps where NTP already grounds representations. |
| **NextLat** — Teoh et al., arXiv:2511.05963 (NeurIPS 2026; v7 Nov 25 2026) | Auxiliary next-latent regression: `D(h_t, e(x_{t+1})) -> stopgrad(h_{t+1})`; SmoothL1 + optional KL to predicted next-next token distribution; optionally recursive horizon d≥2; no inference architecture change; claimed compact belief states/data efficiency/better reasoning & planning; 1.3B/100B FineWeb-Edu preserves NTP perplexity and gives mixed small downstream deltas; ablation: SmoothL1 alone primary driver (Countdown 50.7% vs GPT 33.1%; KL alone 38.2%; both 54.8%). | **Open**: `github.com/JaydenTeoh/NextLat` (PyTorch; `models/model_nextlat.py`; `torch>=2.6`; configs). | **Primary H1 mechanism**, adapted with a smaller residual MLP head (`d/4` hidden) to stay <1% params; additive NTP; document-boundary mask. We do not use NextLat code as a dependency; we implement our own compact `jepa_lm.py` and cite the objective. |
| **LLM-JEPA** — Huang, LeCun, Balestriero, arXiv:2509.14252 (ICLR 2026) | JEPA objective between paired views (Text/Code or NL-RX pairs): predict embedding of one view from the other alongside NTP; finetuning and some pretraining with paired sequences. | **Open**: `github.com/rbalestr-lab/llm-jepa` / `github.com/galilai-group/llm-jepa` (Apache-2.0). | **Rejected as primary**: needs paired views/structured text-code pairs, adds forward passes for views, and doesn't directly define a plain-corpus pretraining signal. Mention as future view-construction branch if paired data exists. |
| **V-JEPA 2** — Assran et al., arXiv:2506.09985 (Meta) | Masked video latent prediction + action-conditioned world model/planning; large-scale video pretraining. | **Open**: `github.com/facebookresearch/vjepa2` (MIT). | Inspiration for action-conditioned/latent planning (H4/LR-JEPA), not feasible at this scale/domain; do not run video models. |
| **ProteinJEPA** — Ofer, Shahaf, Linial, arXiv:2605.07554 (v2 Sep 2026) | Predict half-depth hidden states of a teacher given unmasked sequence as auxiliary to MLM; cosine beats MSE; masked-position target only; JEPA-only collapses; random-init gains small/inconsistent (p=.059); complements NTP/MLM rather than replacing. | Code linked (anonymous 4open.science repo; check at build time). | **Design lessons**: keep NTP CE as main loss; use normalized/stable SmoothL1; ensure target informativeness/health gates; expect effects to be structure-sensitive and possibly small from scratch; report multiple seeds, never JEPA-only. |
| **Representation Without Reward: A JEPA Audit for LLM Fine-Tuning** — Sengupta, arXiv:2605.15394 (May 2026) | 22 training-time auxiliaries on Llama-3.2-1B LoRA / NL-to-regex; several change geometry, but none survive multiple-comparison correction; decoder-visible JEPA gets positive CE gradient cosine yet exact match stays inside seed noise; full fine-tune replication null. | No code found needed. | **Evaluation lesson**: do not gate on representation probes/geometry alone; primary endpoints must be decoder-visible held-out loss/capability; controls and multiple seeds required. |
| **One-Step Next-Latent Prediction Is Not a World Model** — Wang, Cai, Hong, arXiv:2609.36227 (Sep 2026) | One-step regression learns a conditional mean, not a roll-out kernel; open-loop error grows with horizon; isotropy penalty depends only on marginal; nonlinear/non-injective observations need short windows. | Analysis paper. | **Scope discipline**: H1 is a one-step representation/regularization objective, not a "world model"; do not claim rollouts; multi-step/long-window (H2/StepJEPA) is a separate hypothesis; report rollout diagnostics only. |
| **LR-JEPA: Language-Reasoning JEPA** — Laitenberger, Haller, Akbik, arXiv:2612.35332 (Dec 21 2026; ICLR 2027) | Each derivation step as action; predicts embedding of resulting sentence; jointly trained energy/TD head estimates steps-to-solution; test-time latent planning over candidate actions; from-scratch reasoning on deductions/arithmetic DAGs; solves longer-than-trained problems. | Paper only at scan time; no public repo found. | **H4 future branch** for language planning/agent tool steps; heavier harness, keep after H1/H3. |

**Actionable synthesis.** The strongest open, pretraining-compatible mechanism
is NextLat's next-latent dynamics objective (H1). StepJEPA is the strongest
step-level latent-reasoning mechanism (H3) but needs reimplementation and a
step-segmented benchmark. V-JEPA 2/LeJEPA contribute anti-collapse and
world-model framing; ProteinJEPA and the two audits supply the cautionary
controls: keep NTP, measure decoder-visible metrics with fresh data and paired
seeds, verify target informativeness/collapse, and never sell one-step MSE as a
plannable world model.

---

## 4. Candidate hypotheses and critical assessment

### H1 (PRIMARY) — LM-Latent-JEPA: next-latent dynamics objective on Atom Zero pretraining

- **Hypothesis:** adding a small stop-gradient next-hidden-state prediction
  loss (conditioned on the next token embedding) to Atom Zero causal LM
  pretraining forces the final hidden state to become a compressed belief
  state, improving held-out NLL on E0 and on fresh unseen-domain pretraining
  slices at matched or <1% extra trainable parameters, with inference graph
  unchanged.
- **Why different from R9–R18:** real 63M Atom Zero pretraining corpus/backbone
  (not synthetic skill traces); self-supervised future latent target with
  stop-gradient (not offline same-capacity dense teacher/same-step distillation);
  decoder-visible NLL/transfer gates (not 720-row synthetic exact-match); no
  consumed E-splits or seeds.
- **Why it could succeed:** NextLat reports the latent SmoothL1 term alone is
  the main driver of big reasoning/planning gains and preserves LM perplexity at
  1.3B/100B; our 63M Modern+Muon model has strong baseline infrastructure,
  cheap extra head, and local GPU feasibility; belief-state compression has a
  plausible mechanism for multi-step/code/math structure; if it works, it
  directly feeds Atom Zero pretraining and can later be combined with Gated
  DeltaNet recurrent states.
- **Local-GPU feasibility:** proven by timing probe: 13.8M Modern+Muon runs
  ~25.7k tok/s on RTX 3050 6GB (2.1GB peak); 50M-token pilot ~33 min/run;
  9 runs ~5 h locally, $0. 63M runs ~9.7k tok/s locally (400M tokens ≈ 11.4h/run
  → not practical for 12 local runs) but ~1.04 h/run on Lium 4090 (~$0.30/h).
- **Biggest failure risks / cheap falsification:** (i) NLL effect near zero at
  this scale (NextLat 1.3B gains are small/mixed on perplexity; audit says
  geometry gains may not reach decoder) → local pilot paired Δ and T1 fail at
  $0/$4; (ii) gain is just generic regularization/extra params → `latent_perm`
  and `sigreg_only` controls; (iii) collapse or trivial copy prediction → T4
  effective-rank/energy + prediction-gain-over-copy gate; (iv) target leaks
  future tokens → predictor sees only `h_t` and `e(x_{t+1})`; target `h_{t+1}`
  is a detached label, same causal information as next-token CE; masked at EOS.

### H2 (SECOND) — Block-JEPA with EMA target + SIGReg on pooled block latents

- **Hypothesis:** pool each fixed 32-token block into K=2 latent slots
  (`StepEncoder`); a small block-causal predictor forecasts the next block's
  slots from prior blocks; target slots come from an EMA target encoder
  (stop-grad), with SIGReg on predicted/target slots and MSE/cosine loss,
  trained as a training-only auxiliary on Atom Zero pretraining.
- **Why different:** genuine masked/future-block JEPA with EMA target encoder
  and multi-slot coordinates (I-JEPA/V-JEPA/LeJEPA lineage), not token-level
  self-distillation; hierarchical block prediction rather than one-step token.
- **Why weaker as first test:** EMA target encoder requires an extra forward
  pass (~30–50% wall overhead) or careful target caching; more hyperparameters
  (block size, slots, EMA decay, loss weight); R17 predictor-latent collapse
  and R18 target-uninformative failures show the EMA/target design is brittle;
  no direct published LM-pretraining NLL evidence at 63M scale. Best pursued
  after H1 or as a parallel branch if H1 is NLL-neutral.
- **Cheap falsification:** same local pilot harness with block-pooled targets;
  if EMA targets collapse (rank <3) or provide no gain over masked-block token
  CE control, stop.

### H3 (STANDALONE LOCAL BRANCH) — StepJEPA-style latent step reasoning from scratch

- **Hypothesis:** a 19M-parameter shared causal transformer with step role
  embeddings, block-causal masks, K=2 slot step encoder, predictor over prior
  latent steps, step decoder, halting head, SIGReg, and self-rollout can solve
  procedurally generated compositional deduction/arithmetic tasks from scratch
  and extrapolate OOD depth beyond matched No-JEPA and explicit-CoT controls.
- **Why different:** step-level latent chain with adaptive halting and
  readable decoding (StepJEPA mechanism); no frozen dense teacher, no
  `skills_v24`; evaluates OOD depth generalization / reasoning capability.
- **Why not first:** official StepJEPA code is not released → reimplementation
  fidelity risk (masked roles, target encoder noise, decoder, rollout schedule);
  requires a fresh synthetic trace generator and several controls; risks
  looking like another synthetic harness; does not directly improve Atom Zero
  pretraining at 63M even if successful; 19M from-scratch 40-epoch training on
  A100 took 1.1h in paper, likely ~8–15h/run on RTX 3050 (still local-feasible
  at smaller budget/multiple runs but slower). Keep as second local branch to
  build once H1 mechanics exist (StepEncoder/predictor/SIGReg already exist).
- **Cheap falsification:** a single-seed 19M ProntoQA-style / depth-extrapolation
  pilot vs matched No-JEPA; if No-JEPA matches or explicit CoT wins at equal
  compute, stop before multi-seed confirmation.

### H4 (FUTURE) — LR-JEPA-style outcome latent planning for tool/agent steps

- **Hypothesis:** on deterministic tool-transition traces, a small language
  world model predicts the latent embedding of the next state given the current
  state and candidate action; an energy head scores steps-to-goal; test-time
  planning picks the lowest-energy imagined action.
- **Why not now:** requires a new agent/tool trace corpus and verifier harness,
  overlaps existing deterministic tool planner/product constraints, and is
  heavier than H1/H2; LR-JEPA code not found open at scan time.
- **Cheap falsification:** offline next-state retrieval on a small fresh trace
  set before any RL/planner; if latent next-state prediction is no better than
  lexical/BM25, stop.

### Rejected / do-not-repeat list

- Same-harness fresh-split synthetic skill loop (R9–R14; E1–E14, seeds 0–69).
- Offline dense-teacher same-step hidden-state/model distillation (R7–R14,
  R16, R18) — ceiling and uninformative target failures.
- EMA multi-target/shuffled target skill JEPA (R17) as a primary (collapse).
- Looped transformer, TTT residual as primary objective, dense retrieval JEPA
  reranker, JEPA-only training without NTP (ProteinJEPA JEPA-only collapse;
  StepJEPA still trains answer/decoder CE).
- Claiming a one-step latent predictor is a roll-out world model
  (`arXiv:2609.36227`).

---

## 5. Recommended concrete design — LM-Latent-JEPA (frozen-preregistration style)

> This section is written in the style of a frozen prereg, but **it is not
> frozen and nothing has been run**. Freeze requires: Stage 0 completion
> (for any Stage 1 calibration), exact code/test file SHA-256 pins, slice
> manifest SHA-256s, unused-seed audit receipt, and a committed prereg on a
> new branch before any Stage 1 trained run.

### 5.1 Objective, architecture, parameter budget

**Backbone (both stages):** `TransformerLM` with `modern_block=True`
(RoPE, RMSNorm, SwiGLU, QK-norm, value residual, gated attention),
`causal_sdpa=True`, `seq=512`, vocab 8192, tied head; Muon optimizer on 2D
hidden matrices and AdamW on embeddings/norms/1D (existing `atomzero.muon`
routing; exact branch logic reused from `research/train_dense_lm.py`).
Default forward path, state_dict keys, logits, and inference are unchanged.

**Hidden tap:** `h = model.ln(trunk(x))` — the final pre-head normalized hidden
state `(B, T, d)` that is fed to the tied `head`. Implementation adds an
additive `forward_with_hidden(x) -> (logits, h)` (or equivalent flag) sharing
the exact same computation; CPU contract test asserts `forward(x)` logits are
bit-identical and state_dict unchanged.

**Latent dynamics head (training-only):**

```
z_t      = LayerNorm([h_t ; e(x_{t+1})])        # dim 2d, e = tied token embedding lookup
g_t      = h_t + MLP(z_t)                       # 2 hidden GELU layers (2d -> H_dyn -> H_dyn -> d)
L_latent = mean_valid SmoothL1(pred_t, stopgrad(h_{t+1}), beta=1.0)
```

- `H_dyn = d/4` (63M: 192; pilot: 96) → exact params: 63M head **483,456**,
  trunk **63,027,047**, total trainable **63,510,503 (+0.767%)**; pilot head
  **121,920**, trunk **13,791,401**, total **13,913,321 (+0.884%)**. Both
  within the program's 1% capacity tolerance on total trainable; trunk params
  are exactly identical to the confirmed baseline; head is dropped at
  inference/eval (`eval.json` reports trunk params and separately logs head
  params / total trainable; capacity gate is on trunk exact equality plus
  total overhead ≤1%).
- **Valid mask:** exclude transitions where either the current token or the
  next token is the corpus end token (`END_ID=2`), and the final position
  (no `h_{t+1}`). This prevents document-boundary targets; no attention mask
  change (same as baseline trainer).
- **Stop-gradient:** target `h_{t+1}` is detached; gradients flow into `h_t`
  (source state) and head parameters, not into the target hidden state. No
  future-token leakage: predictor conditions only on `h_t` and `e(x_{t+1})`.
- **Primary loss:** `L = CE + lambda_latent * L_latent`. Proposed frozen
  default `lambda_latent = 1.0` (NextLat default; init probe on 63M random
  tokens showed CE ≈9.14 and SmoothL1 ≈0.24, so the term is bounded and same
  order as NextLat's normalization). The fixed Stage 0 pilot and Stage 1
  confirmation use `lambda_latent = 1.0`; no lambda grid/tuning in either
  gate. (An optional, separately budgeted dev-only `{0.25, 0.5, 1.0}`
  diagnostic on D0 may be run after Stage 0 closes and documented before
  Stage 1 freeze; it is not part of Stage 0's 9-run gate and cannot alter
  Stage 1 eval data.) Record the frozen `lambda_latent` in Stage 1 prereg.
- **Optional SIGReg variant (Stage 0/secondary, not primary):**
  `L_total = CE + lambda_latent * L_latent + beta * SIGReg(pred_valid)` with
  `beta=0.1`, using `atomzero.jepa.sigreg` on flattened valid predicted latents
  (256 deterministic directions, 17 knots, t_max 3.0). Named `latent_dyn_sigreg`;
  if Stage 0 shows a clear advantage on D0, Stage 1 primary may freeze this
  variant before Stage 1 launch (documented in Stage 1 prereg); otherwise
  primary stays pure `latent_dyn` and `sigreg_only` is the Stage 1 control.

### 5.2 Model configurations and recipes

| Config | dim / layers / heads / ff | Params trunk | Role |
|---|---|---:|---|
| **P15 pilot** | 384 / 6 / 6 / 1024, modern_block | 13,791,401 | Stage 0 local RTX 3050 |
| **M63 confirmation** | 768 / 8 / 12 / 2048, modern_block | 63,027,047 | Stage 1 Lium 4090 (confirmed modern+muon shape) |

**Stage 0 local pilot recipe (exploratory, frozen at Stage 0 launch):**
P15, seq 512, batch 16, grad_accum 4 → 32,768 tokens/step; steps **1526** →
**50,003,968 tokens**; AdamW lr 6e-4 (betas .9/.95, wd .1), Muon lr 0.02,
momentum .95, ns_steps 5, wd .1, scale standard, warmup 16, cosine;
`causal_sdpa=True`, no gradient checkpointing; seeds **20261251–53**; eval on
dev slice D0 (fresh FineWeb-Edu slice, Section 5.4), 64 windows; arms `base`,
`latent_dyn` (primary), `latent_perm` (control); 3 arms × 3 seeds = 9 runs.
JEPA head optimizer: separate AdamW with base lr 6e-4 and the same cosine
schedule (head params not passed to Muon; documented in checkpoint metadata).
Head init uses a separate seeded generator so trunk initialization is
bit-identical across arms for the same seed; data order identical across arms
(same `ChunkSampler` seed).

**Stage 1 confirmation recipe (frozen style; do not launch before freeze):**
exact confirmed 63M Modern+Muon recipe: dim 768, layers 8, heads 12, ff 2048,
seq 512, batch 32, grad_accum 8, steps **3052**, tokens **400,031,744**;
AdamW lr 6e-4, betas [.9,.95], eps 1e-8, wd .1; Muon lr .02, momentum .95,
ns_steps 5, nesterov true, wd .1, scale standard; warmup 16; cosine; causal
SDPA; no gradient checkpointing; vocab 8192; tokenizer `chat_en_bpe8k.json`
SHA `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`;
corpus shard 1GB SHA `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`;
seeds **20261261–63**; arms `base`, `latent_dyn` (primary), `latent_perm`,
`sigreg_only`; 4 arms × 3 seeds = **12 runs**, one attempt, no reruns after
scoring, no seed dropping, no frozen-eval tuning.

### 5.3 Arms and exact differences

| Arm | Params trainable (M63; trunk + head) | Objective | Purpose |
|---|---:|---|---|
| `base` | 63,027,047 (63,027,047 + 0) | CE only | Paired control; confirmed Modern+Muon recipe. |
| `latent_dyn` (**PRIMARY**) | 63,510,503 (+483,456) | `CE + lambda * L_latent` (stop-grad next hidden) | JEPA hypothesis. |
| `latent_perm` (control) | 63,510,503 (+483,456) | Same as primary but latent target paired with a shifted batch row `(b+1) % B` (same tokens, same loss/profile, wrong correspondence) | Isolates genuine transition prediction from extra params/generic auxiliary regularization. Still predicts something (other sequence's future state) so uses full head capacity. |
| `sigreg_only` (control) | 63,027,047 (0 head) | `CE + beta * SIGReg(h_valid)` on flattened final hidden states (beta=0.1 proposed; exact beta frozen in prereg) | Isolates generic isotropy/regularizer benefit without prediction/head. |
| `latent_dyn_sigreg` (optional separately budgeted variant, not in fixed Stage 0 9-run gate) | +483,456 | `CE + lambda * L_latent + beta * SIGReg(pred_valid)` | LeJEPA-flavored variant; only becomes Stage 1 primary if a documented Stage 0 dev-only comparison ran and Stage 1 prereg freezes it before Stage 1 launch. |

- Each Stage 1 arm records `trunk_params=63,027,047`, exact head params,
  total trainable, `eval.json` params computed from trunk only (eval script
  loads only trunk `state`), and `total_trainable_params` separately; capacity
  contract verifies trunk equality and head overhead ≤1% (`483,456 < 630,270`).
- For Stage 0 P15: head 121,920 (0.884%); trunk 13,791,401; total 13,913,321.

### 5.4 Datasets, seeds, and fresh evaluation slices

**Training data (both stages):** the confirmed pin: first 1GB prefix
(`data/corpus_v6_shard_1gb.bin`, 500,000,000 uint16 tokens, SHA
`ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`) of
`byjameson/atom-zero-corpus-v6` `tokens.bin` (full 12,000,007,500 bytes,
6,000,003,750 tokens, SHA
`76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`). The
first 1GB is entirely the FineWeb-Edu block; **no token beyond the 1GB shard
is used in training**. The slice preview manifest documents source blocks and
exact offsets from the public corpus manifest.

**Fresh held-out evaluation slices** (all far beyond the training shard, never
seen by any prior Atom Zero or JEPA run; all are uint16-le slices fetched by
HTTP Range from the pinned full corpus and verified by SHA-256; each slice =
64 non-overlapping windows of 513 tokens = 32,832 tokens = 32,768 target tokens,
evaluated exactly like `eval_pretrain.py`: x=ids[:-1], y=ids[1:], token-mean CE):

| Slice | Role | Domain / source block | Token start | Byte range (inclusive) | SHA-256 (preview, pin at freeze) |
|---|---|---|---:|---|---|
| `dev_fineweb` (D0) | Stage 0 dev only | FineWeb-Edu | 1,000,000,000 | 2,000,000,000–2,000,065,663 | `5a39fcd5042f94a67c6eae7ec7041793454ae9d1c7353be63dbb8a85cf75ca18` |
| `fresh_fineweb_far` | Stage 1 primary suite | FineWeb-Edu | 2,000,000,000 | 4,000,000,000–4,000,065,663 | `5a656ff5a99dd6eb03ba84ad8c5e195d0fcb1d2f37de505325e251901c9b69e5` |
| `fresh_wikitext` | Stage 1 primary suite | wikitext | 3,857,655,081 | 7,715,310,162–7,715,375,825 | `56267ae42574d63f89d2e6e2d72c48f511c3d3b17ff85924e1928ee4d4099941` |
| `fresh_code` | Stage 1 primary suite | code | 4,445,402,910 | 8,890,805,820–8,890,871,483 | `8803a2fe52c6f3e392660bc61d442c0de0efd614a677ca60090a3c0719aedfdd` |
| `fresh_math` | Stage 1 primary suite | math | 5,185,404,244 | 10,370,808,488–10,370,874,151 | `43d59a3d2fe0bc40830f6579cacb4a0832a04a142bc68c262b67d63f074af18d` |
| `fresh_smoltalk` | Stage 1 primary suite | smoltalk | 5,484,863,513 | 10,969,727,026–10,969,792,689 | `49690613a6b98fcbfb7c73210026081d7b25ed2f4f98bffbc0dbbee75c60e398` |
| `fresh_ultrachat` | Stage 1 primary suite | ultrachat | 5,854,864,123 | 11,709,728,246–11,709,793,909 | `b397e50dfcbef1ceab5b7947a68c16d2196cbc1de82d820f1f3702ddf5502e1a` |

- The design probe fetched each 65,664-byte slice on 2026-12-29 and decoded
  the prefixes: the six domains are visibly correct (FineWeb prose, wikitext
  markup, Apache-license Python source, MetaMath polynomial solution, SmolTalk
  assistant-style prose, UltraChat prose); token ids valid in `[0,8192)`; no
  end token issues. Preview is `research/jepa_newdirection_slices_preview.json`.
  **Freeze requires** regenerating slices/offsets from the pinned full-file
  manifest, re-fetching byte-identical SHA-256s, and constructing a frozen
  `research/jepa_newdirection_slices_manifest.json`; any mismatch fails
  closed. If manifest source order differs from `make_corpus_v5.py` sequential
  order, regeneration must use actual block offsets and re-scan the decoded
  prefix/domain; totals must match 6,000,003,750 tokens.
- **E0 (standard, reported as co-metric):** last 64 windows of shard 1 via
  `research/eval_pretrain.py --windows 64 --seq 512` (same windows as
  modern/muon confirmations). D0 is not used in Stage 1 gates; the six fresh
  slices are not used in Stage 0.
- No overlap: training uses only shard 1 tokens [0, 500,000,000); D0 is
  [1,000,000,000, 1,000,032,832); all Stage 1 fresh slices start at token
  index ≥ 2,000,000,000 and are disjoint from D0, from each other, and from
  shard 1. Zero overlap is verified by integer range checks and SHA pins in
  contracts.
- **Consumed-evidence separations:** no `skills_v24` files opened, no E1–E14
  splits, no seeds 0–69 or 20261221–20261237.

### 5.5 Metrics (decoder-visible primary/transfer + mechanism diagnostics)

- **E0 NLL:** token-mean cross-entropy over standard 64 E0 windows (bpb too).
- **Fresh-domain macro NLL:** equal-weight macro mean over the six fresh slices
  of per-slice token-mean CE; report each slice, bpb, and `fresh_macro`.
- **Mechanism metrics (T4):** on a fixed held-out batch from E0 windows (first
  8 windows; deterministic): 
  - `collapse_metrics` (`atomzero.jepa.collapse_metrics`) of predicted latents
    `pred_valid` and target latents `h_{t+1,valid}`: effective_rank,
    energy_fraction, mean_cosine;
  - latent prediction error `L_latent` vs **copy baseline** `L_copy =
    SmoothL1(h_t, h_{t+1})` on valid transitions: require prediction gain
    `1 - L_latent/L_copy >= 0.10`; report per-dim MSE/cosine and per-position
    error.
- **Non-gating diagnostics:** paired seed deltas and 95% t-CIs; per-domain
  deltas; latent rollout acceptance length (NextLat-style: greedily decode
  from predicted latents with the tied LM head using actual next tokens vs
  self-sampled; report mean accepted draft tokens for lengths 1–8); linear
  lookahead probes (ridge from `h_t` to next-block mean pooled token embedding
  at offsets 1/8/32) as geometry diagnostics only (not capability claims);
  throughput, wall seconds, peak memory; train-loss curves and latent-loss
  components per step (log every 20 steps).

### 5.6 Stage 0 gate (local RTX 3050, P15, 50M tokens, seeds 20261251–53)

All conditions fail-closed; any integrity failure → STOP. Stage 0 is a screen,
not a capability claim; its only authority is "spend ~$4 on Stage 1?".

- **S0-G0 integrity:** 9/9 runs complete 1526 steps / 50,003,968 tokens, finite
  losses, exact config/param/trunk-hash/per-seed-init equality, data order
  equality, D0 slice SHA match, no D0/confirmation overlap, no forbidden seeds.
- **S0-G1 mechanics/health (primary `latent_dyn`, all 3 seeds):** head params
  == 121,920; trunk == 13,791,401; on D0 predicted and target latents pass
  effective_rank ≥ 3.0 and energy_fraction ≥ 0.05; prediction gain over copy
  baseline ≥ 0.10; CE finite and `base` final D0 NLL < 6.0 nats (sanity; model
  learns, not broken).
- **S0-G2 directional signal:** paired mean over 3 seeds
  `Δ_D0 = NLL_latent_dyn(D0) - NLL_base(D0) <= -0.005 nats`; at least 2/3
  per-seed deltas < 0; and `latent_dyn` mean D0 NLL < `latent_perm` mean D0
  NLL with at least 2/3 paired deltas `(latent_dyn - latent_perm) < 0`.
  (The fixed 9-run pilot is exactly 3 arms × 3 seeds; `latent_dyn_sigreg`
  is not part of the Stage 0 gate and is only a separately budgeted dev-only
  diagnostic if pursued before Stage 1 freeze.)
- **Decision:** if S0-G0/G1/G2 all true → freeze Stage 1 prereg and run Lium
  confirmation. Otherwise → record local pilot result (including exact paired
  deltas, health, and blocker) and do not spend Lium money; next action would
  be a new preregistered hypothesis (H2/H3), not tuning on consumed evidence.

### 5.7 Stage 1 confirmation gates (frozen style; 63M, 12 runs, fresh seeds 20261261–63)

- **G0 integrity/provenance:** 12/12 runs complete 3052 steps / 400,031,744
  tokens; finite; exact config/CLI/corpus/tokenizer/seed/param/trunk-hash
  records; per-seed initial trunk hashes identical across arms; data order
  identical; all slice SHA pins verified; `lambda_latent`, `beta`, arm set,
  seeds, eval manifest and source file SHA pins match prereg; no forbidden
  seed consumption; fail-closed on any mismatch.
- **G1 baseline anchor:** `base` mean E0 NLL ≤ 3.10 nats (68M+muon reference
  2.948 on 20261227–29; fresh seeds expected ~2.95); all `base` runs complete
  and finite; fresh slices all finite >0.
- **T1 primary efficacy (E0, paired):** mean over 3 seeds of
  `ΔE0 = NLL_latent_dyn(E0) - NLL_base(E0) <= -0.01 nats` **and** all 3
  per-seed `ΔE0 < 0`. (Same threshold/strictness as the program's architecture
  confirmations.)
- **T2 fresh-domain transfer (six unseen-domain slices, paired):** mean over 3
  seeds of `Δfresh_macro = macro_domain(primary - base) <= -0.005 nats`, at
  least 4/6 domain mean deltas < 0, and no single domain mean delta
  > +0.02 nats. (Macro weights each source equally; per-domain values reported
  regardless.)
- **T3 causal specificity vs controls:** (a) primary beats permuted control on
  E0: mean over 3 seeds of `Δ(primary - latent_perm) <= -0.005 nats` with
  ≥2/3 per-seed deltas < 0; (b) primary is at least as good as generic
  regularizer on E0: mean `Δ(primary - sigreg_only) <= 0.0 nats`.
- **T4 latent mechanism/health (primary final checkpoints, all 3 seeds,
  fixed E0 probe batch):** predicted-latent and target-latent
  effective_rank ≥ 3.0 and energy_fraction ≥ 0.05; mean_cosine ≤ 0.95 for
  pred/target (report, not collapse); latent prediction gain over copy
  baseline ≥ 0.10 on valid transitions; finite; all metrics match aggregate
  recomputation.
- **Decision:** **PASS** iff G0, G1, T1, T2, T3, T4 all true; **PARTIAL** iff
  G0/G1/T1 true but any of T2/T3/T4 false (no promotion; record and stop);
  **NO-GO** otherwise. No post-hoc gate/threshold/domain/seed changes; E0 and
  fresh slices are scored once per frozen prereg; all 12 runs kept; no retries
  for scores (only technical `--resume` on identical flags).
- **Claims if PASS:** PASS permits proposing an optional default-off
  pretraining flag `--jepa-latent nextlat` in a follow-up branch and testing
  it on other confirmed backbones (Gated DeltaNet hybrid, Modern+DeltaNet,
  TTT) with fresh seeds. It is not a product/release/capability/ASI claim.

### 5.8 Budget / TTL estimate

| Item | Stage 0 local (RTX 3050 6GB) | Stage 1 Lium (1× RTX 4090) |
|---|---|---|
| Model/tokens | P15 13.79M; 50,003,968 tokens/run | M63 63.03M; 400,031,744 tokens/run |
| Arms × seeds | 3 × 3 = 9 runs | 4 × 3 = 12 runs |
| Measured/estimated speed | probe ~25.7k tok/s (batch16 seq512 Modern+Muon); ~33 min/run train | confirmed modern+muon ~3,750 s/run (106.6k tok/s); latent overhead expected ≤~5–10% (same forward + small MLP) |
| Wall | ~5.0–6.0 h total (sequential, one job) | ~12.5–14.5 h total (sequential; 12 runs × ~1.05–1.2h) |
| Cost | $0 (local power only) | ~$3.8–4.4 at $0.30/h spot for ~13–14.5 h; cap $6; TTL 18 h self-destruct schedule; expected spend ~$4 |
| Memory/disk | peak ~2.1 GB GPU (probe); artifacts ~20–50 MB | peak ~6–8 GB (batch 32+grad_accum fp16; model+optimizer ~1.5GB + activations); artifacts ~100–300 MB (12 trunk checkpoints ~63M×4B×12≈3.0GB if all saved; save final trunk only or compress / upload selective; plan disk ≥6GB; checkpoints optional archive) |
| Data | shard 1GB download + D0 65,664 B range fetch | shard 1GB download already required by modern protocol; fresh slices 6×65,664 B range fetch; bundle pins small |
| Prepare/verify | ~0.5 day code/tests + bundle audits | freeze + bundle + Lium watch (~1–2h human/agent overhead) |

Note: Stage 1 artifacts with 12 checkpoints (~3GB) are larger than R18's
skill checkpoints (~7MB each); the runner should save the final trunk
`state_dict` only (plus metadata) and upload/archive per-run eval JSONs first,
with checkpoint retention optional/pinned by hash; plan disk accordingly.

---

## 6. Implementation plan (files, tests, runner/watcher)

All on a new branch from main; these are **proposed** files (not written in
this design-only deliverable except the two design docs):

1. **`src/atomzero/jepa_lm.py` (new)**
   - `LatentDynamicsHead(dim, hidden, vocab_embedding_module_ref)`:
     LayerNorm(2d) → Linear(2d,H)→GELU→Linear(H,H)→GELU→Linear(H,d), residual
     `+ h_t`; explicitly does **not** own token embedding (uses tied
     `model.tok`), so no extra embedding params; param-count helper/assertions.
   - `lm_latent_loss(hidden, token_emb_next, eos_id, variant, ...)`:
     valid mask (non-EOS current/next, t<T-1); SmoothL1 mean over masked
     elements; optional SIGReg on flattened valid predictions; perm variant
     (batch-shift target); returns loss parts + diagnostics.
   - `latent_health_and_gain(model, head, windows, device)`: fixed-batch
     effective_rank/energy/cosine and SmoothL1 prediction vs copy baseline;
     optional greedy latent-rollout acceptance probe.
2. **`src/atomzero/transformer.py` (minimal additive change)**
   - `forward_with_hidden(x) -> (logits, h_pre_head)` sharing a single
     `_forward_impl` with `forward`; default `forward(x)` must return exactly
     the previous logits and state_dict keys unchanged (bit-exact test on CPU).
   - No new parameters, no config keys needed for base; JEPA head lives outside
     `TransformerLM` (training-only module).
3. **`research/train_dense_lm.py` (additive, default-off flags)** or a
   **sibling `research/train_lm_jepa.py`**. Recommended: additive flags in
   `train_dense_lm.py` to reuse exact optimized baseline loop/checkpoint
   metadata:
   - `--jepa-mode {none,nextlat,nextlat_sigreg,perm}` default `none`;
   - `--jepa-weight` default 1.0 (guard exact allowed values), `--jepa-hidden`
     default 0 (=d/4), `--jepa-sigreg-weight` default 0.1,
     `--jepa-lambda-target` etc. fail closed on invalid combinations;
   - checkpoint saves trunk `state` exactly as before (so `eval_pretrain.py`
     strict load works) and stores `jepa_head` + `jepa_config` +
     `trunk_params`/`head_params`/`total_trainable_params` in extra payload
     fields; optimizer state excludes/separately stores head; `--jepa-mode none`
     must produce bit-identical checkpoints/logs for same seed vs main baseline
     (CPU contract test with tiny model; no GPU training in tests).
   - Head init generator seeded separately; record initial trunk hash.
4. **`research/eval_lm_jepa.py` (new)** — trunk-only eval on E0
   (`eval_pretrain.py` compatibility) + fresh slice suite via manifest
   (range-fetch/SHA-verify each slice; compute per-domain/macro CE/bpb) +
   T4 mechanism probes (latent health/gain, rollout acceptance) for latent
   arms; emits fail-closed JSON with slice/manifest/checkpoint hashes;
   `--device cpu` supported for contract tests.
5. **`research/jepa_newdirection_slices_manifest.json` (freeze artifact)** —
   generated from preview + full-corpus pinned source ranges; includes
   `schema`, full corpus SHA/bytes/URL, source block token counts from
   manifest, slice byte ranges + SHA-256s, usage roles (dev vs fresh), and
   `status: frozen` only after verification; contract tests assert exact
   manifest SHA and range/hash checks.
6. **Runner/bundle/watcher/aggregate/contracts** (clone
   `modernmuon_confirmation_*` structure, adapted names
   `jepa_lm_jepa_confirmation_*` / stage configs):
   - Stage 0 local runner + Stage 1 frozen config/bundle builder + pod runner
     (pins verification, corpus download/verify, eval slice download/verify,
     CLI help check, per-run train/eval JSON, resume, fail-closed metadata),
     watcher (TTL/spend guard, artifact download, pod destroy, `lium ps`
     confirmation), aggregate (G0/G1/T1–T4, paired deltas, seed/domain
     reports, fail-closed stop), and bundle metadata;
   - Contract tests: pinned SHAs, forbidden seeds/splits, tamper rejection,
     eval/aggregate exact number checks on synthetic fixtures, default-off
     bit-identical baseline checks, `latent_perm` pairing determinism, EOS mask,
     stop-gradient (`target.grad is None`), parameter counts exact
     (63,027,047 / 63,510,503; 13,791,401 / 13,913,321), preflight rejects
     wrong slices/seeds.
7. **Docs/results after runs:** `docs/JEPA_ROUND19_LM_JEPA_PREREG.md` (frozen
   before Stage 1; Stage 0 prereg/plan separate), result docs for Stage 0 and
   Stage 1 with exact hashes/counts, failed runs retained; archive receipts
   as program convention.

**Existing files not to modify:** all existing `docs/JEPA*.md`, existing
`research/jepa_*` applied scripts/manifests, `src/atomzero/jepa.py` (unless
importing helpers; no behavior change), and any main repo state. Main repo
must stay clean/untouched by this work.

---

## 7. Relationship to Atom Zero architecture loop; next steps after this branch

- **JEPA feeds Atom Zero:** if LLJ passes, it becomes an optional training-only
  pretraining objective (default off) that can be tested on the other confirmed
  Atom Zero backbones with fresh seeds: Gated DeltaNet hybrid (linear/recurrent
  state should particularly benefit from belief-state compression via latent
  dynamics), Modern+DeltaNet stack, TTT memory; the latent dynamics head can
  later support latent lookahead/self-speculative decoding or memory planning
  (only after separate capability/serving gates). It also adds a new objective
  axis to architecture interactions (objective × backbone), complementing the
  architecture screen loop.
- **Atom Zero feeds JEPA:** confirmed backbone, corpus, tokenizer, held-out NLL
  protocol, archive/bundle discipline, and fresh-slice evaluation. The new
  fresh multi-domain slices can serve future JEPA/LM research branches (pin
  once; never use for training).
- **If H1 fails/partial:** do not tune on consumed E0/fresh slices or repeat
  same-harness loops. Record negative evidence, then open H2 (Block-JEPA with
  EMA + SIGReg, explicitly testing multi-slot/hierarchy and extra-forward cost)
  or H3 (StepJEPA-style local reasoning branch) under a new prereg with fresh
  seeds and fresh slices. H1's Stage 0/1 code (hidden tap, head, slice suite,
  fail-closed runner) is reusable infrastructure for both.
- **Longer horizon:** if next-latent one-step shows signal, extend to
  multi-step recursive latent rollout (H=2/4, NextLat-style `mtp_horizon`) and
  test whether it beats one-step on lookahead/planning without collapsing; this
  directly addresses `arXiv:2609.36227` ("one step is not a world model").
- **Do not claim** world-model/planning/ASI from H1; no product wiring on the
  research branch.

---

## 8. Risks, open questions, falsification map

| Risk / open question | Why it matters | Cheap test / mitigation |
|---|---|---|
| Effect near zero on held-out NLL | NextLat's LM gains are mostly reasoning/planning at 1.3B/100B; NLL "preserved" vs baselines; our scale 63M/400M | Stage 0 local paired Δ_D0 gate stops before Lium spend; Stage 1 T1 strict; negative result recorded. Open question: maybe downstream reasoning probes (H3) are needed rather than NLL. |
| Geometry gain without decoder-visible gain | `arXiv:2605.15394` audit: JEPA auxiliaries may not change exact-match beyond noise | Primary endpoints are decoder-visible held-out NLL on E0 and six fresh domains; mechanism probes are non-gating diagnostics except health/gain sanity. |
| Extra params/regularization confound | Adding any head/aux loss can change optimization | Trunk params exact equal; total overhead <1%; `latent_perm` same head/loss/params with wrong correspondence; `sigreg_only` no head; T3 requires primary to beat both. |
| Collapse or trivial copy predictor | R17 collapsed (rank 1.63); a predictor can learn identity | T4 effective_rank ≥3/energy ≥.05, prediction gain over copy baseline ≥10% on held-out transitions; stop-grad; NTP CE grounding (JEPA-only explicitly rejected). |
| Hyperparameter (lambda, lr, head width) | `lambda=1.0`/width d/4 adapted from NextLat without local validation | Defaults fixed for the Stage 0 gate; an optional separately budgeted D0-only diagnostic may check `{0.25, 0.5, 1.0}` and must be documented before Stage 1 freeze; no Stage 1 tuning. Risk documented. |
| Document/EOS boundaries | Corpus packs docs with END_ID=2; chunk windows cross boundaries; plain baseline attention crosses docs | Mask latent loss where current or next token is EOS and final position; test with synthetic EOS; keep CE identical to baseline. |
| Eval slice ordering/domain assumption | Source offsets derived from sequential builder; if wrong, domains mislabeled | Design probe decoded each slice and confirmed distinct domains; freeze regeneration re-verifies from pinned manifest and fails closed on any mismatch. |
| Statistical power / noise | E0 has 32,768 tokens; fresh slice each 32,768 tokens; 3 paired seeds | Paired seeds share init/data order; report per-seed deltas/CIs; thresholds fixed a priori; fresh 6-domain macro reduces variance; do not add seeds post hoc. |
| Budget overrun | 4090 wall/price variance; 12 runs × 400M tokens | Measured baseline wall 3,750 s/run; latent overhead bounded small; TTL 18h self-destruct schedule, spend cap $6, watcher destroys pod after download; no launch without Stage 0 pass + audit. |
| "JEPA" overclaim | One-step objective is not a rollout world model | Do not claim world-model/planning; rollout acceptance is diagnostic; H2/H3 for multi-step. |

**Open questions to resolve during Stage 0 build:** (1) confirm `lambda_latent
= 1.0` and the separate-AdamW head schedule do not let latent loss dominate CE
on P15/D0 (log both scales; any change would be a separately budgeted D0-only
diagnostic documented before Stage 1 freeze, not a silent tune); (2) does
`latent_perm` distractor still teach useful generic features (if so, T3a
handles it); (3) whether `H_dyn=d/4` underfits the dynamics vs d/2 (diagnostic
only; primary stays within 1% total trainable budget); (4) whether the
fresh-domain slices are too hard at 63M/400M (check base NLL per domain; still
valid transfer signal, but T2 threshold fixed a priori; if base is near
uniform, T2 is weak — flag at Stage 0 report, do not tune on it).

---

## 9. Local RTX 3050 design probe (exploratory, not gate evidence)

Measured 2026-12-29 on the idle **NVIDIA GeForce RTX 3050 6GB Laptop GPU**
(torch 2.13.0+cu126, fp16 autocast, Muon+AdamW, random-token micro-batches, no
corpus, no convergence training; script was a temporary design probe outside
the repo):

| Model | Config | Batch×seq | Measured tok/s | Peak alloc | Notes |
|---|---|---:|---:|---:|---|
| P15 pilot | dim384 / 6L / 6H / ff1024 modern | 16×512 | **25,687** | 2.07 GB | 10 timed steps after 2 warmup |
| ~25M | dim512 / 6L / 8H / ff1536 modern | 16×512 | 24,101 | 2.63 GB | sanity scale point |
| M63 base | dim768 / 8L / 12H / ff2048 modern | 16×512 | **9,672** | 4.42 GB | 6 timed steps after warmup |
| M63 + d/2 latent head | same + 1,036,800 head params (batch 8) | 8×512 | 6,002 (short 6-step run, baseline same run 5,082) | 2.99 GB | head forward + SmoothL1 + SIGReg; ~+0.8GB at batch 8 |

Param counts verified from the actual `TransformerLM` class:
P15 trunk 13,791,401; P15 + d/4 head 121,920 = 13,913,321 (+0.884%);
M63 trunk 63,027,047; M63 + d/4 head 483,456 = 63,510,503 (+0.767%);
M63 + d/2 head 1,036,800 = 64,063,847 (+1.645%, rejected for primary to stay
≤1%). The latent objective probe showed initial CE ≈9.14–9.18, SmoothL1 ≈0.24
(β=1), SIGReg ≈0.04 at random init, finite backward and gradients to both
trunk and head. These timings are exploratory only and must be re-measured in
the Stage 0 runner (`--bench`/first steps) before freezing budgets.

---

## 10. Immediate next build step (effort estimate)

1. **Build + CPU contract tests (recommended immediate next step, ~3–5 h agent
   time, $0):** create branch/worktree; implement `src/atomzero/jepa_lm.py`
   (`LatentDynamicsHead`, masked SmoothL1 + optional SIGReg loss, health/gain
   probe), additive `TransformerLM.forward_with_hidden` (bit-exact default),
   additive default-off JEPA flags in `research/train_dense_lm.py`, and
   `tests/test_jepa_lm.py` + `tests/test_jepa_newdirection_contracts.py`
   (shapes/EOS mask/stop-grad/params/default-off bit-exact/slices SHA/forbidden
   seeds). Add frozen slice manifest builder `research/build_jepa_lm_slices.py`
   and eval script `research/eval_lm_jepa.py` with CPU tests.
2. **Stage 0 local pilot (~5–6 h wall, $0):** download 1GB shard once, verify
   SHA, run 9 P15 runs (3 arms × 3 seeds, 1526 steps, D0 eval + T4 probes),
   aggregate fail-closed, write `docs/JEPA_ROUND19_STAGE0_RESULT.md`. If S0
   passes, freeze Stage 1 prereg/config/bundle.
3. **Stage 1 confirmation (~13 GPU-h on 1×RTX 4090, ~$4, only after Stage 0
   pass and audit):** freeze prereg with all SHA pins + unused-seed audit;
   run 12 M63 runs on Lium; watcher downloads artifacts + destroys pod; aggregate
   E0 + fresh six-domain suite + T4; write result doc; archive receipt.
4. **After result:** if PASS, propose optional pretraining flag + Gated
   DeltaNet backbones loop; if NO-GO/PARTIAL, record and open H2/H3 under a
   new prereg (do not rerun/tune consumed data).

---

### Appendix A — Fresh slice verification log (design-time preview)

- Corpus full file: `https://huggingface.co/datasets/byjameson/atom-zero-corpus-v6/resolve/main/tokens.bin`,
  bytes 12,000,007,500, tokens 6,000,003,750, SHA
  `76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`.
- Public `manifest.json` (fetched 2026-12-29): source token counts sum exactly
  to 6,000,003,750; sequential source order from `research/make_corpus_v5.py`
  gives block ranges in preview JSON. Verified by decoding prefixes from each
  slice (snippets in preview JSON; all token IDs in `[0,8192)`; min/max printed
  in probe log).
- Each slice fetch: HTTP Range `bytes=[2*tok_start, 2*(tok_start+32832)-1]`
  returned exactly 65,664 bytes; SHA-256 recorded in Section 5.4 preview table.
- Re-run this at freeze from the committed builder script; never commit the
  raw binary slices if the manifest + range fetch is sufficient (manifest
  itself pinned in prereg).

### Appendix B — Proposed freeze-time pin checklist (not yet done)

- [ ] Stage 0 result committed (metrics, gate booleans, code/seed/slice SHAs);
      chosen `lambda_latent`/optional variant documented.
- [ ] Source SHA pins: `src/atomzero/jepa_lm.py`, modified
      `src/atomzero/transformer.py`, `research/train_dense_lm.py`,
      `research/eval_lm_jepa.py`, runner/schema/watch/aggregate/bundle files,
      tests; corpus shard + tokenizer + slice manifest SHA-256s.
- [ ] Unused-seed audit: 20261251–53 and 20261261–63 absent across main and
      all worktrees (fail-closed script receipt); E1–E14/skill seeds untouched.
- [ ] Fresh slice manifest regenerated/verified against full-corpus SHA; no
      token range intersects training shard or consumed evidence.
- [ ] Blocker audit: no pod/GPU launched before freeze; no frozen file
      modified; main clean.
