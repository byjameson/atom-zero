# JEPA → Atom Zero: applied-branch proposal after Round14/15 PASS and Round16 multi-family arith+date

Date: 2026-12-23  
Status: design/pre-registration proposal only. No implementation, no main-repo/worktree edits, no GPU jobs run, no product or capability claim. All files for this task are under `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_design`.

Recommended first applied branch: **`research/jepa-applied-round1`** (Candidate A below: a small learned latent skill fallback for arithmetic/date word problems that the deterministic exact-skill tools do not handle). Product code stays unchanged until the applied gate passes.

---

## 1. Evidence summary (Round6–16): what is proven, what is not

### 1.1 Round-by-round status

| Round / branch | Task / model | Outcome | Key numbers (3-seed mean unless noted) |
|---|---|---|---|
| R6 `research/jepa-round6` | synthetic mod-8 ring, instruction-only, recurrent JEPA | **NO-GO** (G1–G4 false) | collapsed to output prior (~.10-.11); not evidence |
| R7 `research/jepa-round7` | small-ring curriculum, role/step JEPA | **NO-GO** | recurrent models near chance; tokenlm shallow only |
| R8 `research/jepa-round8` | role-slot recurrent executor, dense CE control | **PARTIAL** | rolejepa/rolece both ~.995-1.0 at d16/d32; JEPA gap +.0033/+.0046 < .10 |
| R9 `research/jepa-round9` | final-CE-only role-slot curriculum | **PARTIAL** | rolejepa 1.0 vs rolece_final .9987; gap below .10 |
| R10 `research/jepa-round10` | synthetic mod-8, fixed depth-4, 88.8k-param `RoleLatentModel` | **PASS** | rolejepa_final ~.99-1.0 across d1-d32 vs rolece_final .8965 (d4)/.8379 (d16)/.8040 (d32); dense teacher 1.0; oracle state-code targets |
| R11 `research/jepa-round11` | synthetic fixed depth-6 replication | **PASS** | rolejepa_final .9368/.9206/.9277 at d6/d16/d32 vs rolece_final .7923/.8112/.8223; dense teacher 1.0; still synthetic |
| R12 `research/jepa-round12-apply` | real-token `skills_v24` trace executor on frozen holdout50 | **NO-GO** (anchor failed) | dense anchor rolece_dense .0367 arith / .0000 date; under-trained 800-step config; holdout50 opened |
| R13 `research/jepa-round13` | generated real-token arith executor, EMA text-encoder target | **NO-GO** (G2 false) | rolejepa_final .4215 vs rolece_final .3804 (gap +.0411 < .10); dense anchor .8122; tokenlm .0478 |
| R14 `research/jepa-round14` | generated real-token arith, **dense-teacher latent JEPA** | **PASS** | rolejepa_final **.6339** vs rolece_final **.4017** (gap **+.2322**); dense teacher **.8187**; tokenlm .0478; 1.34M params, 1000 steps, ~164 s/run RTX 3050; eval SHA `70f08356…` |
| R15 `research/jepa-round15` | fresh-seed/split replication of R14 | **PASS** | rolejepa_final **.6108** vs rolece_final **.3689** (gap **+.2419**); dense teacher **.7904**; tokenlm .0459; eval SHA `613eb1f8…` |
| R16 `research/jepa-round16` | generated **multi-family arith+date**, dense-teacher latent JEPA, 3000 steps, 4200 train/family | **finishing as of 2026-12-23; no committed aggregate yet** | Provisional temp artifacts only: rolece_dense 3 seeds arith .8856 / date .7615; rolejepa_final 3 seeds arith .9141 / date .8037; rolece_final 2 of 3 seeds arith .6583 / date .7239 (s2 pending); tokenlm pending. Provisional gaps ~+.25 arith / ~+.08 date / ~+.16 combined; likely G1/G2 (via combined rule) but **not a result until s2 + tokenlm + aggregate are committed**. |
| JEPA dense retrieval Rounds1–5 (`docs/JEPA.md`) | DocMemory / reranker JEPA line | **NO-GO** (2026-12-21) | free-form dense far below lexical (e.g., 6/120 top1 vs 30/120); validation Stage B failed; applied gain did not replicate; latency/refusal risks. Keep lexical/BM25 primary. |

### 1.2 What is actually established

- **Mechanism:** with sparse final-answer token CE only, adding a predictor-MLP MSE loss against frozen per-step hidden states of a same-seed dense-CE teacher trained on the same train split, plus `0.1 * sigreg`, causally improves final-answer exact match for a small real-BPE-token recurrent skill executor on generated arithmetic. It replicated on two independent generated sources/splits (R14/R15: +.2322, +.2419) with 3 seeds, healthy collapse metrics (`effective_rank` ~3.6, `energy_fraction` ~.59), full extraction, and an unchanged inference graph (the JEPA predictor is training-only; inference uses encoder + recurrent cell + decoder).
- **Round16 (provisional):** the same direction appears across two generated families trained mixed; arith gain is large, date gain appears positive but likely below the per-family .10 threshold, so the pre-registered combined rule (`combined gap >= .10` and each family gap `>= -.02`) is the relevant one. Final outcome must come from the committed aggregate, not from temp run JSONs.
- **Scale/cost:** all real-token PASS evidence is from a from-scratch **1.29–1.34M-parameter** model (`dim=96`, 2 transformer layers, ff=256, hidden=256), trained in minutes per run on the local RTX 3050. It is not a product-tier model.

### 1.3 What is NOT established

- No product behavior change, no product-level accuracy, latency, retention, safety, refusal, or user-prompt evidence.
- No natural/user prompt evidence: R14/R15/R16 train and evaluate on **generated** arith/date tasks from `research/skill_acquisition_v24.py`; R16 eval is same-distribution (same templates, fresh numbers/dates) and date training was calibrated to a restricted date pool for learnability.
- No transfer evidence to existing `skills_v24` holdout50 (templates/domains/dates differ; R12 failed there).
- No evidence at 1.5B/Qwen product tier or with QLoRA, and no evidence that the dense-teacher latent objective transfers to pretrained models or long-form chat.
- **The dense teacher (`rolece_dense`) is not a JEPA model.** Its accuracy is an anchor/upper reference, not a JEPA win. Beating `tokenlm` alone is also not JEPA-specific evidence; the only relevant comparison is matched `rolejepa_final` vs `rolece_final`.
- R10/R11 are synthetic symbolic evidence only; R8/R9 are PARTIAL; R12/R13 are NO-GO; dense-retrieval JEPA remains NO-GO. No ASI/RSI, general-capability, Terminal-Bench, or release claim follows from any round so far.

---

## 2. Ranked candidate applied integration ideas

Ranking favors: (a) closeness to the validated dense-teacher latent JEPA regime (sparse final-only supervision, small real-token executor), (b) a concrete product path that can be measured end-to-end without touching main, (c) local RTX 3050 / CPU feasibility, (d) risk of regression to existing strong product behavior.

### Candidate A (Rank 1 — recommended): Learned latent skill fallback for arithmetic/date word problems

**Why first:** it is the most direct applied test of the R14–R16 mechanism on **existing committed Atom Zero skill data**, in a product-like path, with a tiny model that trains and runs locally. It is also a real product gap: deterministic exact-skill tools handle none of the `skills_v24` word-problem prompts (verified: `parse_exact_skill` and `route_accepted_tool` handle **0 / 2400 arith_train and 0 / 2400 date_train** prompts), so those prompts currently fall through to the model path, where the v24 1.5B adapters scored 86–89/100 arith and only 15/100 date on holdout50 (v24 gate rejected on date).

**Exact product module / API hooks (wiring only after applied gate passes):**
- `src/atomzero/chat_server.py`:
  - `accepted_tool_answer(prompt)` (line ~3961) calls `route_accepted_tool(prompt)`; keep this **first and unchanged**.
  - New `skill_fallback_answer(prompt)` (prototype name) called in the message/generate dispatch after `accepted_tool_answer` returns `None` and before model generation (dispatch sites around lines ~5075–5095 and ~5213–5233), only when safety verdict is `None`.
  - Add opt-in server config flag (e.g., `--skill-latent-fallback`, default off) and a pinned checkpoint path; never a default dependency.
- New product module (only on the later product branch): `src/atomzero/skill_latent.py` — `SkillLatentExecutor`, `load_skill_latent(path)`, `answer_skill_prompt(prompt) -> dict | None`; returns `{"answer": "Answer: <final>", "final": ..., "skill": "arith"|"date", "template": ..., "source": "skill_latent"}` only after deterministic validation; any parse/validation/exception returns `None` so the existing model path handles it.
- `src/atomzero/skill_tools.py` `parse_exact_skill(prompt)` (line 166) and `src/atomzero/accepted_tools.py` `route_accepted_tool(prompt)` (line 153) remain unchanged and are always checked first.
- `research/skill_v24_router.py` `route(prompt)` (safety cues → base, format cues → base, `Answer: <integer>` / `Answer: YYYY-MM-DD` or skill cues + number → arith/date) is the deterministic gate: the learned fallback is invoked only when `route(prompt) in {"arith", "date"}`, `parse_exact_skill(prompt) is None`, and `route_accepted_tool(prompt)["handled"]` is false.
- Validation hook: `research/eval_skill_trace.py` `extract_final` / `extract_ok` / `score` and `src/atomzero/instruction_verifier.py` `parse_check`/`select_answer` (via `verifier_pipeline.choose_candidates` if used as an extra candidate) to verify the extracted integer/ISO date against the prompt's check kind; if invalid, fall back to the model.

**Behavior change after wiring (if gate passes):** for routed arithmetic/date word problems not handled by deterministic tools, Atom Zero can answer with a ~1.3M-parameter CPU-capable executor (source `skill_latent`) instead of relying on the large model; on invalid/low-confidence output it returns `None` and the existing model path is unchanged. Deterministic tools, safety checks, router, and all other routes are untouched. Default-off flag means zero behavior change unless enabled.

**Why a JEPA latent objective could measurably help here:** the product fallback must answer from the prompt without emitting a full solution trace, i.e., it is exactly the sparse final-answer supervision regime where R14/R15 showed a +.23/+.24 JEPA-specific gain. The dense-CE teacher on the same train split supplies per-step hidden-state targets (intermediate arithmetic/date state) without giving `rolejepa_final` dense token CE; `sigreg` prevents collapse. In the simulated product path, the measurable difference is final-answer exact match (and verifier-pass coverage) of `rolejepa_final` over matched `rolece_final`, plus latency of a tiny model vs the model path.

**Cost / risk:** low compute (~12 tiny runs, ~1–2 h local RTX 3050; CPU contract tests only); no product code edits on the research branch. Risks: tiny model may underperform the 1.5B adapters on in-distribution arith; internal frozen eval is same-template; transfer to holdout50/domain-shift date templates is uncertain; strict verifier/fallback discipline required so wrong answers are never auto-emitted; if gate fails, stop rather than tune on frozen eval.

### Candidate B (Rank 2): Training-only dense-teacher StepJEPA auxiliary objective for the product skill adapter tier

**Exact product module / API hooks:**
- Training: `research/train_sft_lora.py` (4-bit QLoRA, `--load-4bit`, `--init-adapter`, `--kl-ref`, `--kl-beta`, `--rank/--alpha`) and `research/train_v24_local.py` recipe; add a JEPA head/predictor over hidden states at step boundaries or at learned step-query positions, with latent targets from a frozen dense-CE teacher adapter/checkpoint trained on the same train split. Loss = final-answer CE + `jepa_weight * MSE(predictor(h_t), teacher_h_t.detach())` for valid steps + `sigreg_weight * sigreg(h_t)`; dense teacher not used by the student as token CE.
- Product inference: `src/atomzero/chat_server.py` chat/model provider path and `src/atomzero/adapter_runtime.py` / `src/atomzero/hf_chat.py` adapter loading; JEPA head is training-only so inference graph/latency are unchanged if exported adapter excludes it.
- Evaluation/gates: `research/eval_skill_trace.py`, `research/skill_v24_gate.py`, chat/pipeline/guard suites (`research/chat_quality_eval.py`, `research/eval_v22_pipeline.py`), frozen holdouts `data/skills_v26/holdout19..26` and existing chat/guard frozen slices.

**Behavior change:** product skill adapters (or a future 300M/1.5B tier) learn sparse final-only skill answers better with fewer trace tokens; could reduce trace-emission cost and improve date/arith skill accuracy. **Why JEPA could help:** directly applies R14–R16 dense-teacher latent objective to the product model tier where sparse final-only supervision is used. **Cost / risk:** high — 1.5B 4-bit QLoRA is ~75 min per 600-step adapter run on the local RTX 3050 per the v24 log; 3 arms × 3 seeds × 2 adapters ≈ many hours; Colab T4 or smaller 300M tier may be needed; retention/safety/chat regressions and step-segmentation/target-encoder confounds are significant; evidence is at 1.3M from-scratch, not 1.5B. Rank 2 because highest ultimate product relevance but too costly/confounded for the first applied gate.

### Candidate C (Rank 3 — not recommended to reopen now): Dense-teacher latent reranker for DocMemory / NeuralReranker

**Exact product module / API hooks:**
- `src/atomzero/doc_memory.py` `DocMemory.search` (line ~1600; active reranker blend lines ~1747–1759) and `rerank_hits` (line 237); `src/atomzero/jepa_rerank.py` `JEPAReranker` (`lexical_weight`, `provides_candidates=False`, `rerank`); `src/atomzero/neural_embedder.py` `NeuralReranker.rerank`; `src/atomzero/chat_server.py` `_attach_reranker` (line ~6674) and `doc_answer` (line ~3909); candidate pool = FTS rows + dense candidates, with `lexical_weight` blending lexical `rerank_score` and latent cosine.
- A new objective would train query→evidence-chunk latent prediction with a dense teacher (e.g., lexical-aware/hybrid teacher or cross-encoder) and evaluate top-1/nDCG/MRR on frozen free-form slices plus applied DocMemory source/locator/answer/citation/refusal metrics.

**Behavior change:** rerank FTS hits with a latent semantic score; possible semantic/paraphrase gain where lexical misses. **Why JEPA could help:** dense-teacher latent targets could align query/evidence representations better than prior InfoNCE JEPA; latent prediction could preserve lexical signals via hybrid blending. **Cost / risk:** prior JEPA dense retrieval line is a **NO-GO** (Rounds 1–5: held-out collapse, free-form dense far below lexical, validation Stage B failed, applied gain did not replicate, latency/refusal risks). Lexical/BM25 is already primary and strong; reopening risks latency/refusal regressions and overfitting generator templates. Only revisit with a genuinely new objective and a fresh frozen free-form validation/applied gate; do not rank above skill-fallback or product-adapter work.

### Considered but not ranked: latent plan/state model for `tool_planner.py` / `plan_audit.py` / `verifier_pipeline.py`

`src/atomzero/tool_planner.py` (`TOOL_SPECS`, `MAX_STEPS=3`, `validate_plan`, `execute_plan`, `planner_prompt`) is an allowlisted deterministic executor; `src/atomzero/plan_audit.py` audits plans; `src/atomzero/verifier_pipeline.py` selects verified candidates. A latent world model could score proposed tool sequences before execution, but deterministic tools are already exact on single-tool holdouts (holdouts 19–26) and the product deliberately lets a small model only propose plans inside the validator. No existing frozen composition dataset or product need justifies it before A/B; it would need a new generated composition suite and would still be bounded by the deterministic validator.

---

## 3. Recommended first applied branch & pre-registered gate

**Branch:** `research/jepa-applied-round1`  
**Worktree:** `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_wt` (new temp worktree; local-only; no push)  
**Base:** the final commit of `research/jepa-round16` after Round16 closes and its aggregate is committed (currently frozen prereg commit `4782a758`; do not branch before Round16 s2 + tokenlm + aggregate + `docs/JEPA_ROUND16.md` are recorded). If Round16 final outcome is NO-GO/PARTIAL rather than PASS, do not open this applied branch without a new pre-registration; record the blocker and reassess.

### 3.1 Files to add on the applied research branch (no `src/atomzero/*` edits)

1. `docs/JEPA_APPLIED_ROUND1_PREREG.md` — frozen before any trained run on frozen eval; pins source SHAs, split, tokenizer, mask spec, eval manifest SHA + canonical eval tensor SHA, model config, seeds, gates, ceiling rule, commands, run order.
2. `research/jepa_applied_round1_skill_fallback.py` — data loading/verification, deterministic split, tokenizer, `parse_trace`, `SkillLatentExecutor`/`SkillTokenLM`/`TokenEncoder` (reusing `atomzero.jepa.StepEncoder`, `sigreg`, `collapse_metrics`, `atomzero.transformer.Block`), training/eval loops, `--freeze-eval`, `--save-train-latents`, `--teacher-latents`, CLI compatible with Round16 conventions.
3. `research/jepa_applied_round1_eval_manifest.json` — output of `--freeze-eval`: source file SHAs, split version/seed/counts, per-family/template counts, canonical eval tensor SHA-256, manifest SHA-256 pinned in prereg.
4. `research/jepa_applied_round1_aggregate.py` — verifies manifest/source/eval SHAs, configs, counts, teacher-latent SHA equality; computes per-family/per-seed/per-template exact, extraction, verifier-pass, collapse, latency; applies gates; writes `research/results/jepa_applied_round1_summary.json`.
5. `research/jepa_applied_round1_product_eval.py` — simulated product dispatcher (deterministic tools first → learned fallback → strict extraction/check → fallback-to-model), CPU latency protocol, accepted-tool/router non-interference sanity, secondary holdout50 report (after primary gate only).
6. `tests/test_jepa_applied_round1_contracts.py` — CPU contract tests: input SHA verification, deterministic split and disjointness, eval manifest determinism, mask/causality/shape, no-collapse metrics, aggregate rejects altered config/SHA, simulated dispatcher never overrides deterministic tools and never invokes fallback on base-routed/safety/format prompts.
7. After runs only: `research/results/jepa_applied_round1_summary.json` and `docs/JEPA_APPLIED_ROUND1.md` with exact outcome, gates, hashes, counts, seconds, failed runs.

No changes to `src/atomzero/*`, product defaults, checkpoints, README, or `docs/JEPA.md` on the research branch.

### 3.2 Dataset construction from EXISTING frozen/train data

**Source files (read only; verify SHA-256 before parsing):**

| File | Rows | SHA-256 | Use |
|---|---:|---|---|
| `data/skills_v24/arith_train.jsonl` | 2400 | `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509` | train/dev/eval split source |
| `data/skills_v24/date_train.jsonl` | 2400 | `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8` | train/dev/eval split source |
| `data/skills_v24/manifest.json` | — | `670692cd30550ba775d25ab5ea2f1dc361642b59aad94140740b37836b8783cf` | pins the two source files |
| `data/chat_en_bpe8k.json` | — | `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339` | tokenizer (vocab 8193 with `<mask>` id 8192) |

Do **not** open `arith_holdout.jsonl`, `date_holdout.jsonl`, `arith_mix.jsonl`, `date_mix.jsonl`, `control_mix.jsonl`, or `data/skills_v26/*` during training or tuning. Holdout50 is reported only as a **secondary, non-gating transfer check after the primary frozen gate** (with its manifest SHAs verified); it was opened in R12/v24 and is not a fresh confirmatory slice.

**Frozen deterministic stratified split:** version `skills_v24_train_stratified_applied_v1`, `SPLIT_SEED = 17`, 70/15/15 per family/template. For each family/template, sort rows by `sha256("skills_v24_train_stratified_applied_v1|17|{family}|{template}|{id}")` ascending; allocate `n_eval = round(0.15*n)`, `n_dev = round(0.15*n)`, `n_train = n - n_eval - n_dev`; first `n_eval` rows → frozen eval, next `n_dev` → dev, rest → train. Resulting counts (verified against current files):

| Family | Template | n | train | dev | eval |
|---|---|---:|---:|---:|---:|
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

Split audit (must pass before freeze): normalized prompt/id overlap between train/dev/eval = 0, Jaccard 0, every template present in every split with the counts above; no source row modified; no holdout/mix file opened. Dev is train-derived and used only for non-gating diagnostics/pilot; frozen eval (720 rows) is scored once per pre-registered run and never tuned on.

**Token length audit on current train files (done read-only):** arith max prompt 41, max masked step 7, max final answer 4 tokens (final + EOS); date max prompt 33, max masked step 18, max final answer 9 tokens. `max_seq=128`, `max_answer_tokens=12` fit both families with margin; no truncation/filtering needed (re-verify in `--freeze-eval`).

**Masking/step spec (same as R16 `parse_trace`):** prompt unchanged; parse `row["answer"]` before `. Answer:`; arith splits on `;` into two step blocks, date keeps one block `Start <date>; <op> = <result>`; replace the result span after the last `=` with `<mask>`; in arith steps after the first, replace every standalone occurrence of the previous result in the lhs with `<mask>`; gold step strings (real results/operands) are used only as dense-CE labels and teacher-latent computation; final target tokens = tokenize(`row["final"]`) + `[EOS]`; checks are `row["check"]` (`integer`/`iso_date`) or derived from `final`.

**Frozen eval manifest:** `--freeze-eval` builds canonical eval payload over all 720 frozen eval rows (prompt ids, masked step ids/masks, step result ids/masks, lengths, checks, final answers) and writes `research/jepa_applied_round1_eval_manifest.json` with canonical eval tensor SHA-256 and file SHA-256. Both hashes are committed in the prereg before any trained run; every run records `eval_sha256`/`eval_manifest_sha256`; aggregate rejects any mismatch.

### 3.3 Model, architecture sizes, frozen config

Reuse the R14–R16 `SkillLatentExecutor`/`SkillTokenLM`/`TokenEncoder` code unchanged (same classes, parameter counts, masking, decoding). Feasible on local RTX 3050 8 GB; CPU only for contract tests/smoke.

- `rolece_dense`: `SkillLatentExecutor`, `use_latent=False`; dense per-step result-token CE; learnability anchor + dense teacher. 1,290,752 params.
- `rolejepa_final`: `SkillLatentExecutor`, `use_latent=True`, `jepa_target="teacher"`; final-answer token CE only + predictor MLP `jepa_predictor(h_t)` MSE to same-seed frozen dense-teacher per-step hidden states (all valid steps, detached) × `jepa_weight=2.0` + `sigreg_weight=0.1 * sigreg(h_t)`; 1,340,256 params (extra 49,504-param predictor is training-only and unused by `decode_logits`/`greedy_ids`; inference graph/latency matches `rolece_final`).
- `rolece_final`: identical architecture, final-answer CE only, no JEPA/SIGReg; 1,290,752 params.
- `tokenlm`: matched causal `SkillTokenLM` over prompt + masked step token stream, final-answer CE only; 973,280 params.
- Optional non-gating ablation: `rolejepa_permuted` (teacher latents permuted across examples/steps) to show correspondence matters; only if budget allows, not a gate.

Proposed frozen config (to be confirmed by train-derived dev pilot before prereg freeze, exactly like R16; pilot artifacts `diagnostic: true`, `frozen_eval: false`):

```
steps=2500 (pilot grid 1500/2500/3500; choose one before freeze), batch=64,
dim=96, heads=4, layers=2, ff=256, hidden=256, dec_hidden=256,
max_seq=128, max_answer_tokens=12, lr=2e-3, warmup=100,
min_lr_ratio=.05, weight_decay=.01, grad_clip=1.0, ema_decay=.99,
sigreg_weight=.1, jepa_weight=2.0, jepa_target=teacher,
tie_embeddings=true, train_sampling=all_families (32 arith + 32 date per batch),
eval_batch=64, seeds=0,1,2, one local RTX 3050 job at a time.
```

Teacher-latent provenance: `rolece_dense` saves per-step rollout hidden states for **train examples only** (never dev/eval) to temp `teacher_latents_r1_s{seed}.pt`, records `saved_train_latents_sha256`; `rolejepa_final` same seed loads that file and records identical `teacher_latents_sha256`; aggregate verifies equality per seed.

### 3.4 Baseline vs JEPA comparison and product-level metric

**Matched comparison:** same architecture/data/steps/seeds; only objective differs: `rolece_final` (final CE only) vs `rolejepa_final` (final CE + teacher-latent MSE + SIGReg). `rolece_dense` is the dense anchor/teacher; `tokenlm` is the matched causal LM control.

**Simulated product path (`jepa_applied_round1_product_eval.py`):**

1. safety/format/skill routing: `route(prompt) in {"arith", "date"}` only (base-routed/safety/format prompts never call fallback);
2. deterministic exact tools first: `route_accepted_tool(prompt)` then `parse_exact_skill(prompt)`; if handled, return deterministic answer (unchanged);
3. learned fallback: if `rolejepa_final`/`rolece_final` model is enabled, greedy-decode final answer (max 12 tokens), extract with `eval_skill_trace.extract_final`; validate shape/check (`integer` or `iso_date` and expected kind); if valid return `{"answer": "Answer: <final>", "source": "skill_latent", ...}`; else return `None` and fall back to existing model path (counted as fallback).

**Product-level metrics (frozen 720-row eval; per family and combined; mean over seeds 0,1,2):**
- `fallback_exact`: strict final-answer exact match on frozen eval rows where deterministic tools return None (all 720 rows are deterministic-unhandled; verify this in product eval). Primary metric.
- `verifier_pass_rate` / `extraction_rate`: fraction with extractable, shape-valid final answer; also check exact-vs-check agreement.
- `fallback_rate`: fraction returning `None` (no auto-answer) — should be 0 or near 0 on eval, and 100% on non-skill/base-routed probes.
- `latency`: per-prompt wall time (warmup 20, then all 720 eval prompts, CPU default; optional CUDA report): median and p95 ms for deterministic tool path, `rolece_final`, `rolejepa_final`; compare `rolejepa_final` vs `rolece_final` (same inference graph; require delta <= 5% and absolute budget).
- `accepted_tool_noninterference`: existing accepted-tool frozen slices (e.g., `data/skills_v26/holdout19..26` with their per-holdout manifests) produce identical deterministic answers as baseline (expected 100/100 per domain) and router matrix `research/skill_v24_router.matrix_report()` remains 24/24; base-routed/safety/format prompts invoke fallback 0 times.

Secondary, non-gating after primary gate: report `arith_holdout`/`date_holdout` (holdout50) exact/extraction with verified SHAs as transfer evidence only (do not tune on it).

### 3.5 Pre-registered gates and outcome

All gates apply to frozen 720-row eval (360/family), 3-seed mean unless noted. Any SHA/config/leak/integrity mismatch invalidates the run → **NO-GO**.

- **G0 integrity/leakage:** source file SHAs match table; split counts/quotas match; train/dev/eval normalized prompt/id overlap 0; eval manifest SHA and canonical eval SHA match every run; no holdout/mix file opened during training/pilot; teacher-latent SHA equality per seed; frozen config identical across arms/seeds. If false → NO-GO/invalid.
- **G1 dense anchor learns:** `rolece_dense` exact **>= .50 per family** and extraction **>= .95 per family** (mirrors R14–R16; pilot-calibrated floor may be raised only in the prereg before freeze, never lowered after seeing eval).
- **G2 JEPA-specific gain (primary):** `rolejepa_final - rolece_final` exact **>= .10 per family**, **or** combined rule: combined mean gap **>= .10** and each family gap **>= -.02**. Ceiling rule: if `rolece_final` family mean **>= .90**, that family's G2 is uninformative → NO-GO/INCONCLUSIVE for that family; no eval tuning. If both families ceiling → NO-GO.
- **G3 vs token LM:** `rolejepa_final - tokenlm` exact **>= .10 per family**, or combined gap **>= .10** with each family gap **>= 0**.
- **G4 health + product safety:** `rolejepa_final` collapse `effective_rank >= 3.0` (pilot-calibrated floor can be fixed in prereg), `energy_fraction >= .05`; extraction/verifier pass `>= .95` per family; accepted-tool noninterference passes (deterministic tools unchanged; router 24/24; fallback invoked 0 times on base/safety/format probes); latency median **<= 50 ms**, p95 **<= 150 ms** on CPU for the tiny executor and `rolejepa_final` vs `rolece_final` median/p95 delta **<= 5%** (thresholds confirmed by dev-only timing pilot before freeze).

**Outcome rule:** **PASS** if G0–G4 all true; **PARTIAL** if G0+G1+G2 true but G3 or G4 fails (not product-wiring eligible; record and stop); **NO-GO** otherwise (including anchor failure, ceiling, leakage, collapse, latency/product-safety failure). Results are committed regardless of outcome; no frozen-eval tuning. A PASS only justifies opening a separate product-wiring branch and running its release/retention gate — it is not a product/capability claim by itself.

### 3.6 Seeds, commands, run order

All commands run from `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_wt` (branch `research/jepa-applied-round1`), one GPU job at a time, artifacts in `C:\Users\biris\AppData\Local\Temp\opencode\jepa_applied_round1_artifacts`.

```powershell
# 1. CPU contracts (no trained run)
python -m pytest -q tests/test_jepa_applied_round1_contracts.py tests/test_jepa.py

# 2. Freeze eval manifest before any trained run
python research/jepa_applied_round1_skill_fallback.py --freeze-eval --data-dir data --out research/jepa_applied_round1_eval_manifest.json
# commit prereg + script + manifest (prereg pins manifest SHA and canonical eval SHA)

# 3. Train-derived dev-only pilot (seed 0; diagnostic:true, frozen_eval:false; never eval rows)
python research/jepa_applied_round1_skill_fallback.py --model rolece_dense --seed 0 --steps 1500 --diagnostic --out <art>/pilot_rolece_dense_s0.json ...
python research/jepa_applied_round1_skill_fallback.py --model rolece_final --seed 0 --steps 1500 --diagnostic --out <art>/pilot_rolece_final_s0.json ...
python research/jepa_applied_round1_skill_fallback.py --model rolejepa_final --seed 0 --steps 1500 --diagnostic --jepa-target teacher --teacher-latents <art>/pilot_teacher_latents_r1_s0.pt --out <art>/pilot_rolejepa_final_s0.json ...
# pick/freeze final steps + thresholds in prereg, commit before frozen runs

# 4. Frozen runs, order: rolece_dense s0-2 -> rolejepa_final s0-2 -> rolece_final s0-2 -> tokenlm s0-2
python research/jepa_applied_round1_skill_fallback.py --model rolece_dense --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --save-train-latents <art>/teacher_latents_r1_s0.pt --out <art>/run_rolece_dense_s0.json
python research/jepa_applied_round1_skill_fallback.py --model rolejepa_final --seed 0 --steps 2500 --batch 64 --dim 96 --heads 4 --layers 2 --ff 256 --hidden 256 --dec-hidden 256 --max-seq 128 --max-answer-tokens 12 --lr 2e-3 --warmup-steps 100 --min-lr-ratio 0.05 --weight-decay 0.01 --grad-clip 1.0 --ema-decay 0.99 --sigreg-weight 0.1 --jepa-weight 2.0 --jepa-target teacher --teacher-latents <art>/teacher_latents_r1_s0.pt --data-dir data --eval-manifest research/jepa_applied_round1_eval_manifest.json --device cuda --log-every 500 --out <art>/run_rolejepa_final_s0.json
# repeat s1/s2; then rolece_final s0-2 and tokenlm s0-2 with same common args (no latents)

# 5. Aggregate + product eval + secondary transfer report
python research/jepa_applied_round1_aggregate.py --artifacts <art> --out research/results/jepa_applied_round1_summary.json
python research/jepa_applied_round1_product_eval.py --artifacts <art> --out <art>/product_eval.json --device cpu
# commit summary + docs/JEPA_APPLIED_ROUND1.md
```

### 3.7 Expected runtime and resources

- Data verification/split/tokenization/freeze: seconds on CPU.
- Contract tests + CPU smoke: ~1–2 min.
- Dev pilot: 3–6 runs at 1500 steps, ~3–8 min each on RTX 3050 (or fewer steps for pipeline smoke).
- Frozen runs: 12 runs (4 models × 3 seeds) at 2500–3000 steps; R16 measured 409–800 s for 3000-step `rolece_dense`, 442–493 s for `rolejepa_final`, 410–555 s for `rolece_final`; expect **~1–2 hours total** on local RTX 3050, one job at a time. `tokenlm` is shorter (~1–2 min/run at 2500 steps based on R14/R15 scaling). CPU full training not required; CPU inference eval ~seconds–minutes for 720 rows.
- Product eval/latency: seconds–minutes CPU. No paid compute, no Colab required for this branch.

### 3.8 Risks and mitigations

- **Anchor may fail on natural-ish skills_v24 prompts** (R12 did): mitigate with dev-only pilot before freeze; if dense anchor cannot learn on dev within budget, record NO-GO/INCONCLUSIVE and do not open frozen eval; consider fresh prereg with different budget/data rather than tuning eval.
- **Ceiling / small JEPA gap:** R16 date per-family gap may be below .10; combined rule is pre-registered; if `rolece_final >= .90` family, ceiling rule marks NO-GO/INCONCLUSIVE. Do not tune on eval.
- **Tiny model underperforms product 1.5B adapters:** this branch tests JEPA-specific product-path gain vs matched final-CE control, not superiority over 1.5B; if PASS, product wiring can be opt-in fallback or candidate generator; a later gate can compare against the model path on frozen slices. Do not claim replacement from this gate alone.
- **Template/in-distribution eval only:** primary eval is same templates; holdout50 transfer is secondary/non-gating; product wiring gate must add domain-shift/retention/chat/guard checks before enabling by default.
- **Verifier/refusal risk:** fallback only after safety and deterministic routing; any invalid extraction returns `None`; never bypass empty-query/refusal or deterministic tools.
- **Leakage risk:** never open holdout/mix files during training/pilot; split audit and manifest SHA verification; aggregate rejects mismatches; keep failed runs.
- **Latency risk:** tiny CPU model may still add ms; pre-register budget and measure; default-off flag and fallback to model path; no product change on research branch.
- **Scope/creep:** do not modify product modules on research branch; do not reopen dense retrieval; no paid/remote compute or secrets.

---

## 4. Strict evidence discipline

### 4.1 Product code remains unchanged until an applied gate passes

- On main and on `research/jepa-applied-round1`, do **not** edit `src/atomzero/*`, `chat_server.py`, `doc_memory.py`, `jepa_rerank.py`, `skill_tools.py`, `accepted_tools.py`, `tool_planner.py`, `verifier_pipeline.py`, adapters, or release docs. The research branch only adds `research/jepa_applied_round1_*`, `docs/JEPA_APPLIED_ROUND1*`, tests, and results under temp artifacts/research results.
- The simulated product path imports existing product functions read-only to measure the exact product metric; it is not product wiring.
- Local-only: no `git push`, no PRs, no uploads/posts, no secrets in artifacts/docs/logs; one local GPU job at a time.

### 4.2 Forward-looking product integration criteria (only after applied PASS)

1. Separate product branch (e.g., `product/jepa-skill-fallback`) from main, with its own pre-registered wiring/release gate; keep the research branch untouched.
2. Add `src/atomzero/skill_latent.py` (pure CPU-capable PyTorch inference, checkpoint SHA-256 pinned, no network) and an opt-in `--skill-latent-fallback` flag in `chat_server.py`; default off.
3. Invocation order strictly: safety check → `route_accepted_tool` / `parse_exact_skill` (unchanged, first) → learned fallback only if `route(prompt) in {"arith","date"}` and both deterministic tools return None → strict extraction + `check` kind validation → else `None` → existing model path. Response marked `source="skill_latent"`, `tool="skill_latent"`.
4. Full test suite `python -m pytest -q`; new `tests/test_skill_latent.py` (shape, load, routing order, verifier, fallback/refusal, latency smoke); frozen non-regression suites: accepted-tool holdouts 19–26 (100/100 each unchanged), `skill_v24_router.matrix_report()` 24/24, chat holdout7 >= 38/40, format pipeline >= 62/65, guards (benign >= 15/24, harmful 12/12, identity >= 6/8, filter 12/12 + 12/12 + 0/24) on the unchanged routed path; latency median/p95 within pre-registered budget; no safety/refusal/OOV regression.
5. Only after that separate gate passes: update docs/changelog/version and record evidence with exact counts/hashes; never claim general capability, ASI/RSI, or Terminal-Bench from this skill fallback.

### 4.3 Rollback plan

- Feature flag defaults off; if enabled path shows any regression, set flag off (instant rollback to existing deterministic/model path) and remove the wiring commit from the product branch.
- Checkpoint lives outside the package/data defaults; no main model weights are modified. Research branch can be abandoned without touching main. Keep all failed/partial run JSONs, aggregate, and docs; record exact blocker and do not tune on frozen eval.

### 4.4 What would NOT count as evidence

- R8/R9 PARTIAL or R10/R11 synthetic PASS as product evidence; R12/R13 NO-GO results as positive evidence; prior dense-retrieval JEPA Rounds1–5 (NO-GO).
- R14/R15/R16 generated-task numbers alone, dev/pilot numbers (`diagnostic: true`, `frozen_eval: false`), or temp unaggregated R16 artifacts.
- `rolece_dense` (dense teacher) accuracy presented as a JEPA win; beating `tokenlm` only; beating a weak/untrained baseline; one lucky seed; per-template cherry-picking; in-sample or leaky split; unverified SHAs/configs.
- Collapse metrics alone; ceiling/inconclusive results; latency/refusal/retention regressions; OOV refusal bypass; modifying frozen eval or tuning on holdout50; running holdout after seeing results and calling it confirmatory.
- Simulated product-path numbers presented as shipped product behavior; any product claim before a separate wiring/release gate passes; any ASI/RSI/Terminal-Bench/general-capability claim.
- Secrets, session cookies, API keys, or private data in artifacts/docs/logs; paid/remote runs without destroy/verification; pushing or publishing.

---

## 5. Concrete first experiments / subagent tasks after Round16 closes

Execute in order; tasks 1–2 are read-only/prep and do not modify main or existing worktrees.

| # | Task | Inputs | Outputs / done condition | Blocking rule |
|---|---|---|---|---|
| T1 | **Round16 closeout audit (read-only)** | `jepa_round16_wt`, temp `jepa_round16_artifacts`, `docs/JEPA_ROUND16_PREREG.md` | Verify 12 run JSONs (rolece_dense s0-2, rolejepa_final s0-2, rolece_final s0-2, tokenlm s0-2), manifest/source/eval SHAs, teacher-latent SHA equality, gates, outcome; confirm `research/results/jepa_round16_summary.json` + `docs/JEPA_ROUND16.md` committed; record final commit hash and exact numbers. | Do not start applied branch until committed; if outcome not PASS, stop and record. |
| T2 | **Branch/worktree + prereg scaffold** | T1 final commit | New temp worktree `jepa_applied_round1_wt`, branch `research/jepa-applied-round1`; add `docs/JEPA_APPLIED_ROUND1_PREREG.md` draft + scripts/tests skeletons; verify product file SHAs at base (record in prereg). | No `src/atomzero/*` edits; local-only. |
| T3 | **Dataset freeze + split/manifest audit** | `data/skills_v24/{arith_train,date_train}.jsonl`, `manifest.json`, `data/chat_en_bpe8k.json` | Script verifies SHAs; deterministic stratified 70/15/15 split (table counts); disjointness/template coverage audit; tokenizer length audit; `research/jepa_applied_round1_eval_manifest.json` with canonical eval SHA; commit prereg + manifest + code before any trained run. | Holdout/mix files must not be opened; any SHA/overlap mismatch blocks freeze. |
| T4 | **Baseline reproduction + dev-only pilot** | frozen split (train/dev only), seed 0 | Train `rolece_dense` / `rolece_final` / `rolejepa_final` on dev diagnostic (frozen_eval false; steps grid 1500/2500/3500; no eval rows); confirm dense anchor learns on dev, collapse healthy, latency measured; choose/freeze final steps + G4 rank floor + latency budget in prereg; record diagnostic artifacts in temp `jepa_applied_round1_artifacts`. | Never touch frozen eval; if dense anchor cannot learn on dev, record NO-GO/inconclusive and stop. |
| T5 | **Frozen applied gate runs + aggregate** | frozen prereg/manifest, local RTX 3050 | Run 12 pre-registered runs in frozen order one at a time (save teacher latents train-only; verify SHA equality); run aggregate + product eval (CPU latency, accepted-tool/router noninterference); secondary holdout50 report only after primary; write summary JSON + `docs/JEPA_APPLIED_ROUND1.md` with PASS/PARTIAL/NO-GO, exact counts/hashes/seconds, failed runs; commit locally. | No tuning/selection on frozen eval; keep all runs. |
| T6 | **Independent audit subagent** | T3–T5 artifacts, git status main/worktrees | Verify main repo and existing JEPA worktrees unmodified by applied work; SHAs/configs/eval manifest verified; no holdout leakage; no secrets; evidence claims match outcome; artifact paths under temp dir. | Any violation invalidates gate; record blocker. |
| T7 | **Conditional product wiring scoping (only if T5 PASS)** | T5 PASS summary + checkpoint SHA | Separate product branch plan/implementation behind default-off flag, unit tests, full suite + frozen retention/guard/latency gate prereg; do not merge main until separate gate passes. | If T5 PARTIAL/NO-GO, do not open product branch; keep lexical/deterministic paths unchanged. |

---

## Appendix: key grounded references / SHAs

- R14: `research/jepa-round14` result commit `17b0ee6d`, frozen `7f7a3922`, eval SHA `70f08356ba58e4a35bc302209d7423a751d3a24f3579cd54297670cb6a35d252`, summary `jepa_round14_summary.json`.
- R15: `research/jepa-round15` result commit `2ce1d204`, frozen `ebdb800b`, eval SHA `613eb1f8f48302e740ebe390a01e58ee540589eb899f73a116665bb9c1a1a7b7`, summary `jepa_round15_summary.json`.
- R16: `research/jepa-round16` frozen prereg/code commit `4782a758`; manifest `research/jepa_round16_eval_manifest.json` SHA `de8181b2816568a6ea5def4ba868b2f5d05a0b16a83a274794ff5c1b1e525fe8`; canonical eval SHA `13e3d71fb2468935bf998b7b57fdba821e741dce93058f1acd2d0b70bfe592e4`; generator SHA `388b64bf0a2b7c07e05a087466c39509eb5d0c85954c6e7f3d50de6d82d8f462`; source SHAs arith `164e641975b11749d3a035def78e2ffa55fcb3785b28ee2836e02000cc58b6fe`, date `c9bedcc003aa06b0ab9473a0d7ad78d1dd5fe053e992b8f111fd33a55c774d4a`; summary not yet committed (finishing).
- R10/R11: `jepa_round6_wt` docs/summaries; eval SHAs `3306516007357d82436da43ea667a3043ab10fc7ceed4ef0da8ec1d221887059` (R10), `a1e6e256f18b9b71ae843a43fd10198e6e3333d74e039608e85bce8fd0b03b78` (R11).
- Dense-retrieval JEPA verdict: `docs/JEPA.md` lines 1763–1829, Rounds1–5 NO-GO (2026-12-21); keep lexical/BM25 primary.
- `data/skills_v24/manifest.json`: arith_train `96da686ebcb130345ed22a1bdca0722da2903b789b0c88cc5f0b04c0c5359509`, date_train `2a6792e68a405eb414726804334abe25d66c02d6717c6361088afc3c1bd052c8`, arith_holdout `9e628f3be428969d70ed6c18dfb58504c5c3e4fe4f9dbb7c0331bc2c9bd28d38`, date_holdout `950598196bd8b46376075811d6ffe8869aadb9b1b1be86e3434e946b73a9cc42`; mix manifest `arith_mix 4698e09e…`, `date_mix 988aace9…`, `control_mix 703eebcc…` (not used for training).
- Product reference SHAs at main HEAD `ae49f73b` (pin actual values in prereg at freeze): `src/atomzero/skill_tools.py` `53f25f63369294eeca075e0639241c10fa1e515561cdb0f5ea3d3c0e4f224d8f`; `accepted_tools.py` `0481251fe37fe266851064135cb63298e20f86242458905ae4905f9a25a2fe59`; `chat_server.py` `1db0d5bba375c0298316389ccb41c14e81b4ab5e9b98ca4cfbbe12c028859601`; `instruction_verifier.py` `c87cde7b045ebf881f5247b05ccf16073232b1d7e0d846c57e178ec1c75c739a`; `verifier_pipeline.py` `70af56146dae2352e2891bfae4eb57a5e2f911a71dc8a86e702549a4955658f1`; `doc_memory.py` `72de363b77236e41f7ef864f0af5c3f4bbbd9ef980c437a2f6b88a89602ad7dd`; `jepa.py` `1c27d57a50608fca8f01371c6df9e9337d10a777ab91675455768a67d47f5161`; `jepa_rerank.py` `dec2760013386621d6f3b0e058a56eb6a59c630eeadc3332f93f161b4471e0cd`; `research/eval_skill_trace.py` `e9a12aa33c81628c8707d0175b7d2ea3497814955e9189584c3372b9bc95efd1`; `research/skill_v24_router.py` `b7061894bf15761598120305eab3f97878c622a63205e8a86ea3c4ef26187a5a`.
- Product reference numbers: v24 s23 baseline holdout50 arith 3/100, date 4/100; A arith 86/100, date 1/100; AB arith 89/100, date 15/100 (`docs/V24_EXPERIMENT_LOG.md`, `docs/PREREG_SKILL_V24_TRACES.md`).
