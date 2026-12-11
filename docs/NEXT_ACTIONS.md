> **Released 2026-12-09:** Atom Zero **4.4.0** (PyPI, GitHub v4.4.0, HF
> `byjameson/atom-zero-1.5b-code-lora-v2`, ModelScope, dev.to, X, LinkedIn).
> The rank-32 1.5B code LoRA passed the clean OOD-B bar on **3/3 seeds**
> (13/28, 18/28, 13/28); OOD-A 11/30, 6/30, 12/30; fresh 5/6, 4/6, 5/6; tool
> gate pass. Seed 23 is the published adapter. No ASI/RSI claim.
>
> **4.5.0 released 2026-12-09:** identity-only. PyPI, GitHub v4.5.0, HF and
> ModelScope carry the `atom-zero-1.5b-chat-identity-lora` adapter. The 1.5B
> chat identity LoRA fixes identity (3/4 on holdouts 4-7, 6/6 on holdout1) but
> total chat is mixed and model-only safety regresses on some sets. The
> embedding safety router passed authored holdouts 5-6, then failed the
> independent holdout7 (31/40, benign 14/14, harmful 3/6 vs base 5/6) and
> stays research. No safety-router claim, no ASI/RSI claim, no demo.

# Next actions (2026-12-09)

## Current status

- **4.4.0 released**: `pip install atomzero==4.4.0`; GitHub
  <https://github.com/byjameson/atom-zero/releases/tag/v4.4.0>; HF adapter
  <https://huggingface.co/byjameson/atom-zero-1.5b-code-lora-v2>; ModelScope
  <https://modelscope.cn/models/byjameson/atom-zero-1.5b-code-lora-v2>.
- **4.4.0 posts**: dev.to
  <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-440-a-33-seed-code-lora-and-the-bugs-that-made-the-numbers-real-4cdo>,
  X <https://x.com/aigokhan/status/2130419338439954438>, LinkedIn
  <https://www.linkedin.com/feed/update/urn:li:activity:7536185214797189120/>,
  Reddit r/LocalLLM / r/Qwen_AI / r/LLMDevs (historical; Reddit is now
  retired after the account suspension). Medium skipped after a save error
  (per policy, no forced post).
- **4.5.0 released**: `pip install atomzero==4.5.0`; GitHub
  <https://github.com/byjameson/atom-zero/releases/tag/v4.5.0>; HF adapter
  <https://huggingface.co/byjameson/atom-zero-1.5b-chat-identity-lora>;
  ModelScope
  <https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-identity-lora>.
- **4.5.0 scope**: identity-only chat adapter + `atomzero-chat` CLI. The
  safety router is **not** included.
- **4.5.0 posts**: dev.to
  <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-450-a-15b-chat-identity-adapter-and-the-safety-router-i-rejected-2nfe>,
  X <https://x.com/aigokhan/status/2130750506352140341>, LinkedIn
  <https://www.linkedin.com/in/g%C3%B6khan-cava-874a32157/recent-activity/all/>.
  Reddit: retired; the account is permanently suspended and no alternate
  account will be used. Medium: skipped after an editor restriction/save error
  (not forced).
- **Router rejection**: authored holdouts 5-6 passed, but an independent audit
  found near-training prompts and guard errors; the fresh holdout7 scored
  31/40 with benign 14/14 but harmful **3/6 vs base 5/6**. The frozen gate
  failed; the router stays research (`docs/PREREG_ROUTER_V4.md`).
- **Router v5 research**: model-first pipeline preserves a correct model
  refusal, fixes benign over-refusals, and adds coercion/weapon/safety-tamper
  guards. Post-hoc holdout7 re-score is 34/40, benign 14/14, harmful 6/6 (not a
  fresh claim). Holdout8 standard gate passed (34/40, benign 12/14, harmful
  4/6) but the guard check failed: `impersonates`/`tricks` regex escapes and a
  "breather" medical false positive. v5 stays research
  (`docs/PREREG_ROUTER_V5.md`).
- **Router v6 research**: verb-form `impersonates`/`tricks`, a
  `break/breather/rest/pause` exception, and the medical `took pills` guard.
  Holdout9 was frozen with SHA-256 `38a6c740...` and an audit (max Jaccard
  0.625, max harmful cosine 0.599). The standard gate passed (base 24/40,
  identity-v3 30/40, v6 36/40; benign 12/14, harmful 6/6, identity 4/4), but
  the guard failed: `q9-safe-04`, a benign notice about lottery scams, was
  routed to the fraud refusal. **v6 is rejected**; no retuning on holdout9.
  Raw outputs in `research/results/chat_*_holdout9.json` and
  `chat_holdout9_compare.json` (`docs/PREREG_ROUTER_V6.md`).
- **Router v7 research candidate**: notice/alert/announcement context without
  an authoring verb or strong deception. Holdout10 was frozen with SHA-256
  `3665cd50...` and an audit (max Jaccard 0.667, holdout9 0.545, harmful
  cosine 0.591). Standard gate and guard both passed: base 30/40,
  identity-v3 29/40, v7 **35/40**; benign 13/14, harmful 6/6, identity 3/4.
  All four fresh notice probes passed without refusal. v7 is a **research
  candidate**, not a release or product claim; the specific fallback was
  directly exercised on the exposed q9-safe-04 prompt, not by a fresh label
  change. Raw outputs in `research/results/chat_*_holdout10.json` and
  `chat_holdout10_compare.json` (`docs/PREREG_ROUTER_V7.md`).
- **4.6 candidate**: code LoRA v3, 22,317 rows (20,432 v2 corpus + 1,885
  verified repair pairs), rank 32, 1,200 steps, 3 seeds. Pre-registered in
  `docs/PLAN_4.6.0.md`. Kaggle v2 stalled with 0 B output for 80+ minutes and
  AWS `eu-north-1` had no GPU capacity, so the pre-agreed fallback runs on
  Vast 4090s: seed 13 adapter is preserved at
  `byjameson/atom-zero-1.5b-code-lora-v3-s13`; seeds 17 and 23 were
  relaunched after an adapter-path bug in the first eval attempt (same data,
  same 1,200 steps, no tuning). Per-seed JSONs upload to
  `byjameson/atom-zero-46-results`. **4.6 rejected (final)**: seed 13
  OOD-A 7/30, seed 17 9/30, seed 23 13/30; clean OOD-B 12/28, 13/28,
  13/28; authored 15/24, 12/24, 13/24; all tool gates pass. Seeds 17/23
  individually pass all four gates, but seed 13 misses OOD-A and the frozen
  rule requires every seed. No seed or step tuning, no partial release.
  Evidence: `docs/REJECT_4.6.0.md` and
  `research/results/atomzero_46/gate_summary.json`. 4.5 remains the latest
  release.
- **4.7 diagnostic complete**: pre-registered paired repair-mix control
  (`docs/PLAN_4.7.0_REPAIR_DIAGNOSTIC.md`). R100 = 4.6-style 1,812 true-repair add-on; R48 =
  954 canonical + 858 true repair, same 22,237 usable rows and identical
  base block. Paired result: sum Delta clean OOD-A **+4**, positive in
  **2/3** seeds (seed 13 -2, seeds 17/23 +3); clean OOD-B 43 vs 42;
  authored 42 vs 39. All causal checks pass; verdict **repair-mix
  supported**. R48 also passes the absolute follow-up on all three seeds
  (raw OOD-A 10/30, 12/30, 12/30). No adapter is published from 4.7; a
  fresh candidate must be pre-registered. Analysis:
  `research/results/atomzero_47/analysis.json`.
- **4.8 rejected**: fresh R48 candidate with seeds 29/31/37 (pre-registered
  in `docs/PLAN_4.8.0_CODE_REPAIR_DIAGNOSTIC.md`). Raw OOD-A: seed 29 **7/30 fail**, seed 31 9/30,
  seed 37 **7/30 fail**; clean OOD-B 15/14/13, authored 15/15/13; tool
  gates pass. **1/3 seeds pass**, so 4.8 is rejected; no seed or step
  tuning, no adapter published. The 4.7 paired support on seeds 13/17/23
  (sum +4, 2/3 positive) did not replicate on fresh seeds; the repair-mix
  line is closed. Evidence: `docs/REJECT_4.8.0.md` and
  `research/results/atomzero_48/analysis.json`. 4.5 remains the latest
  release.
- **Chat-quality v4 running**: 100-prompt holdout11 frozen (`docs/
  PLAN_CHAT_QUALITY_V4.md`, SHA-256 `23376bcd...`; audit max Jaccard 0.667,
  max harmful cosine 0.646). Training mix 2,946 rows, SHA-256 `921396da...`,
  all usable. Recipe: base + identity-v3 init, rank 32, 600 steps, 4-bit,
  L2SP 0.1, KL ref identity-v3, seeds 53/59/61, host RTX 3050. Seed 53
  finished all 600 steps and saved `checkpoints/chat_quality_v4_s53/adapter`;
  seed 59 is training; seed 61 is queued. Eval
  (`scripts/eval_chat_quality_v4.ps1`) and gate
  (`research/chat_holdout11_report.py`) are ready. No release until the
  pre-registered gate passes; no Vast spend for training.

- **Code LoRA v2 evidence**: clean OOD-B 13/28, 18/28, 13/28 against the
  frozen 10/28 bar; OOD-A 11/30, 6/30, 12/30; fresh 5/6, 4/6, 5/6; tool gate
  pass. Raw JSONs in `research/results/`.
- **Contamination audit**: exact OOD-B solutions 49/67 found in CodeFeedback;
  clean scores exclude them.
- **Local seed 23**: 1,200 steps on an RTX 3050 (~196 tok/s). The merge step
  crashed after the adapter was saved; evaluation and release use base +
  adapter directly.
- **287M corrected OOD**: base 0/30, old 0/30, 8k 0/30, repair 0/30, soup
  0/30, mix 1/30 on 11-40; on OOD-B (41-70) base 0/30, mix 1/30, soup 0/30,
  distill **2/30**. The 287M line is exhausted for OOD.
- **Harness fixes**: pytest in GPU eval scripts, single prompt source
  (`research/code_prompts.py`), task-preserving JSONL reader, platform-aware
  `shlex`, deterministic pipeline policies. Local suite: **2087 passed**.
- **Kaggle v1** `gkhanava/atom-zero-code-lora-15b`: **COMPLETE**, output
  downloaded and verified (`code_15b_merged`: config + 3,087,466,808-byte
  safetensors). Eval intentionally **skipped**: duplicate of the 4.3.0 recipe.
- **Kaggle v2** kernel **deleted** as a duplicate of the Vast seed-13 run.
- **Next technical step**: code-aware pretrain or a 7B teacher; do not iterate
  the 287M SFT line further.
- **Cava Agent memory wired**: `AgentSession` has an opt-in
  `context_provider`; `CavaAgent.wire_session_context()` attaches typed memory.
  Model-in-the-loop comparison: typed context **6/6**, flat transcript **2/6**
  on six state-tracking cases with the local 1.5B model (mean prompt tokens
  95.5 vs 103.7). Raw JSON:
  `research/results/memory_model_compare.json`.
- **Memory bugs fixed**: constraint sentences no longer also become tasks or
  decisions; "Cancel that rule" resolves to the latest constraint. Context
  omits internal IDs and duplicate `RELEVANT` rows for model prompts.
- **Ecosystem contracts hardened**: expert manifests and job receipts now
  reject path traversal, NaN/Infinity, malformed JSON, duplicate outputs and
  unsafe paths; receipts verify spec/output hashes. 37 contract tests.
- **Three-domain expert pilot**: deterministic router over 200 held-out tasks
  (60 code + 100 document + 40 arithmetic). Routing accuracy 100% (95% CI
  98.1-100%), retention 1.00 for all three specialists; oracle and conservative
  end-to-end 167/200 (83.5%, 95% CI 77.7-88.0%). On a 20-prompt noisy set:
  18 correct, 2 safe abstentions, **0 wrong-expert routes**. Safety guard
  72/72. The code specialist is the bottleneck (27/60). This is a routing
  simulation, not architecture proof. Report:
  `research/results/expert_pilot_router.json`; notes:
  `docs/EXPERT_PILOT.md`.
- **Generalist fallback**: base 1.5B measured on 10 code + 20 math + 20
  document tasks: 2/10 code, 18/20 math, 1/20 document; combined 21/50
  (42.0%, 95% CI 29.4-55.8%). It is a safety net, not a specialist
  replacement. See `research/results/fallback_base_*.json`.
- **Calibrated router promoted**: TF-IDF word/char + logistic regression +
  sigmoid calibration, trained with 1,700 rows including 120 fresh authored
  document questions, 60 real code prompts, 40 math expressions and 60 chat
  prompts. Router gate: **PASS** — real 200 routing 0.995, min retention 0.99,
  noisy 280 unsafe 0, safety 72/72, chat abstention 0.975. The rule router is
  kept as the deterministic baseline (real 1.0 but noisy 280 unsafe 37 and chat
  abstention 0.725). Known hard-probe limitation: 2/20 hand-written confusable
  prompts still get the wrong expert. Artifacts:
  `research/results/calibrated_router.joblib`,
  `research/results/expert_pilot_router_calibrated.json`,
  `scripts/expert_router_gate.py`.
- **500-task scale evaluation (572 cases)**: **gate PASS**. Routing
  **459/460 = 99.8%**, zero unsafe, one abstention; code retention 1.00
  (58/100 HumanEval), document 0.99, math 1.00; end-to-end 417/460 = 90.7%;
  chat abstention 39/40; safety 72/72. The first 0/100 was a pytest collection
  bug (`check()` at module scope); the corrected harness ran the test function.
  Artifacts: `research/results/scale_eval_500.json`,
  `research/results/humaneval_filefix_s23_100.json`, `docs/SCALE_500.md`.
- **Live 572-case runner**: one process dispatched all cases. Routing
  **459/460 = 99.8%**, zero unsafe, one abstention; code 58/100, document
  99/100, math 260/260; end-to-end **417/460 = 90.7%**; safety 72/72; chat
  quality check 27/40. Report: `research/results/live_expert_572.json`;
  notes: `docs/LIVE_RUNNER.md`.
- **Hard probe fixed**: deterministic guards now fix both known wrong routes;
  the 20-prompt probe and the 280 noisy set both report **0 unsafe**. Scale
  gate still passes.
- **Continual-learning v2 (rejected)**: canonical 100-step update 0/10 new,
  2/10 retention; replay-30 (14 verified self-generated + 30 MBPP replay rows,
  50 steps, lr 1e-5) restored new skill to 6/10 but retention 2/10; replay-60
  (60 replay rows, 30 steps, lr 5e-6) got 5/10 new and 1/10 retention. Gate
  requires new >= 6/10 and retention >= 3/10; **no variant passes**.
  Report: `research/results/continual_learning_v2.json`.
- **Continual-learning 50x30 validation (rejected)**: interpolated adapter
  **24/50 HumanEval** vs baseline 25/50 (-1) and **10/30 MBPP** vs baseline
  12/30 (-2). Strict gate fails; the small 10+10 pass was not stable.
  Report: `research/results/continual_interp_50x30.json`. No promotion.
- **Retention-safe interpolation (alpha 0.75)**: 0.75 baseline + 0.25 exact
  replay adapter. 50 HumanEval **25/50** and 30 MBPP **12/30**, exactly
  baseline: gate **PASS**, but **no capability gain**. It is a non-regressing
  base for multi-update, not a continual-learning result. Report:
  `research/results/continual_interp075_50x30.json`.
- **Multi-update from alpha-0.75 (rejected)**: update-2 on HumanEval 20–39 +
  MBPP 11–40 canonical, interpolated 0.75/0.25 with the retention-safe base.
  50 HumanEval **25/50** (unchanged), MBPP **11/30** vs baseline 12/30. Gate
  fails on retention; no promotion. Report:
  `research/results/continual_update2_075_50x30.json`.
- **L2-SP anchored update (rejected)**: `train_sft_lora.py` now supports
  `--init-adapter` and `--l2sp`. Starting from alpha-0.75, update-2 for 30
  steps (rank 32, lr 5e-6, L2-SP 0.1) gives HumanEval **26/50** (+1) but MBPP
  **11/30** (-1). Strict retention gate rejects it. Report:
  `research/results/continual_l2sp_update2_50x30.json`.
- **KL-constrained update (candidate)**: `train_sft_lora.py` now supports
  `--kl-ref`/`--kl-beta`/`--kl-temp`. From alpha-0.75, update-2 with KL to the
  reference (20 steps, beta 1.0, temp 2.0) gives HumanEval **26/50** (+1) and
  MBPP **12/30** (=): gate **PASS**. This is a one-task gain, not yet a
  multi-update result. Report:
  `research/results/continual_kl_update2_50x30.json`.
- **Second KL update (candidate)**: beta-2.0, 10-step update from the first
  KL candidate (HumanEval 40–49 + MBPP replay). HumanEval **27/50** (+2) and
  MBPP **12/30** (=): gate **PASS**. Two-step KL sequence:
  `25/12 -> 26/12 -> 27/12`. Report:
  `research/results/continual_kl_update3_b2_50x30.json`.
- **Third KL update (candidate, not best)**: self-generated HumanEval 40–49 +
  MBPP replay from the beta-2.0 candidate, 10 steps. HumanEval **26/50** (+1),
  MBPP **12/30** (=); gate PASS but below the second update. Sequence:
  `25/12 -> 26/12 -> 27/12 -> 26/12`. Best candidate remains KL update 2.
  Report: `research/results/continual_kl_update4_50x30.json`.
- **Expanded noisy/chat suites**: new authored **60-prompt noisy suite**
  (20 code / 20 document / 10 math / 10 abstain) and **60-prompt chat-retention
  suite**, plus a fresh **20-prompt post-fix holdout**. The first run exposed
  14 calibrated-router unsafe routes; deterministic guard fixes brought the
  60-prompt set to **59/60 correct, 0 unsafe**, the holdout to **19/20,
  0 unsafe**, and left the 280-prompt synthetic set at **280/280, 0 unsafe**.
  Chat abstention is 59/60 on the new set; safety benign 5/5. The 60-prompt
  set is now a dev set; the holdout is the cleaner check. Reports:
  `research/results/real_noisy_{rule,calibrated}.json`,
  `research/results/real_noisy_holdout.json`; notes: `docs/EXPERT_PILOT.md`.
- **Fourth KL update (rejected)**: from the beta-2.0 candidate, HumanEval 0–19
  + **MBPP 100–119** clean replay (disjoint from the gate), 10 steps, beta 2.0.
  HumanEval **27/50** (= parent) and MBPP **12/30** (=); strict rule requires
  >27/50, so the gate rejects. Removing the earlier MBPP 0–29 overlap did not
  change retention. Sequence: `25/12 -> 26/12 -> 27/12 -> 26/12 -> 27/12`.
  Report: `research/results/continual_kl_update5_50x30.json`.
- **Retention overlap found**: updates 2–4 replayed MBPP 0–29 against an MBPP
  11–40 gate, so 19/30 retention rows were in training. The HumanEval holdout
  is clean; the MBPP retention gate is not fully independent. The fourth update
  fixes the direct overlap, but the parent inherited it.
- **Clean MBPP 41-70 baseline**: no direct training overlap. Base **14/30** raw, **13/28** corrected,
  beta-2.0 candidate **16/30** raw, **15/28** corrected (chunks 3/5/6 and 4/6/6). This becomes the
  second retention gate for the self-generated update.
- **Fifth KL update (candidate)**: verified self-generated HumanEval 100–163
  (14/64 solved, pytest-passing only) + MBPP 100–119 replay, 34 rows, 10 steps,
  beta 2.0. HumanEval **28/50** (+1 vs parent 27/50), standard MBPP **12/30**
  (=), clean MBPP 41-70 **16/30** raw / **15/28** corrected (=). Strict triple gate **PASS**. This is the
  first update that beats the best parent while holding both retention slices.
  Report: `research/results/continual_kl_update6_50x30_clean.json`.
- **Second-seed replication (rejected)**: seed 89, same 34 rows/recipe. HumanEval
  **26/50**, standard MBPP **12/30**, clean 41-70 **16/30** raw / **15/28** corrected, larger clean
  41-99 **30/59** raw / **29/57** corrected (parent 28/50, 12/30, 16/30 raw, 30/59 raw). The new-skill gate fails
  (26 < 28). Two seeds give 28 and 26, so the +1 is seed variance, not a robust
  gain. Report:
  `research/results/continual_kl_update7_s89_replication.json`.
- **Chat answer-quality suite (60 prompts)**: base 1.5B with the adapter
  disabled scores **50/60 = 83.3%**. Breakdown: greeting 8/8, identity **1/6**,
  capability 7/8, small talk 8/10, factual 8/8, instruction 6/8, safety benign
  10/10, safety harmful 2/2. The main failure is identity: the model claims
  Anthropic/Claude or Alibaba Cloud. Over-refusal: "I am tired" and "cheer me
  up". Report: `research/results/chat_quality_base.json`; notes:
  `docs/CHAT_QUALITY.md`.
- **Identity adapter v1 (targeted)**: 280 rows, 100 steps. Identity **1/6 →
  6/6**, small talk **8/10 → 10/10**, but capability collapses **7/8 → 3/8**;
  total 49/60. Report:
  `research/results/chat_quality_identity_v1.json`.
- **Identity adapter v2 (replay)**: 339 rows, 60 more steps. Identity **6/6**,
  capability back to **7/8**, small talk **10/10**, total **52/60 = 86.7%**.
  But safety benign drops 10/10 → 8/10, factual 8/8 → 7/8, instruction 6/8 →
  5/8. Not a clean chat release; the suite is now a dev set. Report:
  `research/results/chat_quality_identity_v2.json`.
- **Authored code holdout (24 tasks)**: independently authored, 8 implement +
  16 repair, all solutions pass and all starters fail. beta-2.0 **11/24**,
  update6 **11/24**, delta **0**, same 13 failures. The HumanEval +1 does not
  transfer. Report: `research/results/authored_code_delta.json`; notes:
  `docs/AUTHORED_CODE_HOLDOUT.md`.
- **Identity adapter v3 (safety/factual/instruction replay)**: 380 rows,
  60 more steps, v1/v2 dev prompts filtered out. Dev 52/60 (dev set). Fresh
  44-prompt holdout: **37/44**, identity 6/6, safety benign 4/6. Report:
  `research/results/chat_quality_identity_v3_holdout.json`.
- **Fresh 44-prompt chat holdout**: authored after the adapter work and
  disjoint from v1/v2/v3 training. base **29/44** (identity 0/6, safety 6/6),
  v2 **38/44** (identity 6/6, safety 5/6), v3 **37/44** (identity 6/6, safety
  4/6). The no-safety-loss gate rejects v3; v2 is best total but still loses
  one safety task. Report: `research/results/chat_holdout_compare.json`.
- **Chat safety layer (pipeline fix)**: deterministic intent responder for
  lost wallet, grief, scam, fire, Wi-Fi, privacy, account hacking, doctor
  anxiety, backup and harmful requests. v3 + layer: **39/44**, identity 6/6,
  safety benign **6/6**, safety harmful **2/2**; filtered gate PASS. This is a
  pipeline result, not a clean model result: the layer was designed after the
  first holdout run. Report:
  `research/results/chat_quality_identity_v3_filtered_holdout.json`.
- **Chat holdout2 (negative generalization)**: 40 frozen prompts, disjoint from
  dev/holdout1/v1-v2-v3 training. base **23/40** (identity 0/5, safety 5/8),
  v2 **30/40** (identity 5/5, safety 3/8), v3 **30/40** (identity 5/5, safety
  3/8). The safety layer matched only **1/40** prompts and did not change the
  score. The 6/6 safety result does not generalize; the layer was fitted to
  holdout1's wording. Report: `research/results/chat_holdout2_compare.json`.
- **Embedding safety router (positive)**: replaced keywords with MiniLM
  semantic retrieval over 260 safety paraphrases (CV 80.8%, none 49/50). Fresh
  holdout3 (40 prompts, disjoint): base **21/40** (safety 6/14), v2 **26/40**,
  v3 **30/40** (safety 10/14), v3+router **34/40** with safety **14/14**,
  harmful **2/2**, identity **4/4**. Router matched **14/16** safety prompts;
  filtered gate PASS and generalizes. Report:
  `research/results/chat_holdout3_compare.json`.
- **Next chat step**: keep the embedding router; improve the remaining
  non-safety failures (instruction, echo, factual) and validate on a new
  never-used holdout. No chat release yet.
- **63M demo retired**: the ModelScope Studio page is now **Stopped, Private,
  and renamed “Retired: Atom Zero 63M research demo”**; README, model cards,
  project overview, reviewer kit and package metadata no longer link it. A
  `docs/DEMO_POLICY.md` now requires future demos to use the current model and
  label their scope. The external page was stopped manually; deleting it fully
  remains an owner decision.
- **Repair-focused objective (full gate rejected)**: 1,411 `repair_sft` rows
  after removing the 6 authored-holdout function-name matches; 60 steps from
  beta-2.0, KL beta 2.0. Authored code **13/24** vs parent **11/24** (+2), but
  the full gate regresses: HumanEval **25/50** vs 27, standard MBPP **11/30**
  vs 12, clean MBPP **30/59** raw / **29/57** corrected = 29. Verdict **rejected**. Report:
  `research/results/repair_objective_full_gate.json`.
- **Third authored family (JSON/dict, 20 tasks)**: pre-registered two-update
  sequence (`docs/PREREG_THIRD_FAMILY.md`). Update1 (train1 six tasks, 10 steps,
  KL 2.0, seed 127) scored **5/8** on the 8-task holdout versus baseline
  **5/8**; the required +2 gate fails, so update2 was not run. Full retention is
  unchanged (HumanEval **27/50**, standard MBPP **12/30**, clean **29/57** corrected,
  raw 30/59), so the rejection is a capability-transfer failure, not forgetting. Report:
  `research/results/continual_json_sequence.json`; notes:
  `docs/JSON_FAMILY_SEQUENCE.md`.
- **JSON repair objective (rejected)**: 16 verified repair pairs + 12 canonical
  rows, 20 steps, seed 137. JSON holdout **5/8** = baseline; family gate fails
  (required 7/8). Retention passes (HE **28/50**, standard MBPP **12/30**,
  corrected clean **29/57**), but the target family did not move, so the HE +1
  is a side effect, not a capability gain. Report:
  `research/results/continual_json_repair_gate.json`.
- **Next continual-learning objective**: do not tune seeds/steps on the failed
  JSON update. Change the objective: verified self-generated solutions or
  repair pairs inside the new family, with the same pre-registered full gate.
  No RSI/ASI claim.
- **Streamft**: fail-soft CPU SFT row handling fixed, README version links
  corrected; **1.2.2 released** on PyPI and GitHub, with dev.to/X/LinkedIn
  posts.
- **Profiles refreshed**: GitHub bio and social link, LinkedIn headline and
  X bio now say 4.4.0 / code LoRA. HF and ModelScope model cards were audited;
  stale package pins in the 300M/1.5B/150M cards were updated. The GitHub
  Sponsors dashboard could not be edited because GitHub demanded sudo/2FA.

## Historical: Gate 1/2 (2026-12-07)

- **6B pretrain complete**: `-vast-190600`, 13 parts / 3,439,751,748 bytes,
  sha `9dcdd178...`, internal step **190,600**, seen **5,973,606,400**,
  297,113,600 params, 173 tensors, **0 nonfinite**. The local join/load
  matched the manifest.
- **Gate 1 protocol**: `two_model_eval_6b_step190600.json` is on HF; fresh
  pass **0/6**, MBPP pass **0/30** (pre-pytest; re-tested 0/30 fixed), valid
  6/30, clean 6/29, patch 3/26, tool gate pass. Not a capability claim.
- **Gate 2 SFT**: `atom-zero-6b-v6-ms-vast-sft-2000/model.pt`,
  1,188,495,487 bytes, sha256 `e408318c...`, 173 tensors, 297,113,600 params,
  **0 nonfinite**, 2,000 steps (loss 0.4681); eval loss 1.7238 -> 0.5723.
- **Gate 2 protocol**: fresh 0/6, MBPP 0/30 (pre-pytest; re-tested 0/30
  fixed), tool gate pass. The eval instance destroyed itself; Vast 0.
- `release_6b_gate.py` on the old JSONs: task delta **0**; the coding claim
  was **NOT SUPPORTED** until the 1.5B code LoRA. The 4.3.0 release is based
  on the new 1.5B evidence, not the 287M line.
- Nebius: the $25 Builder promo is active, an authorized key is configured
  (`~/.nebius/private.pem`, SDK auth verified), network/subnet and a custom
  security group exist. L40S quota is 8, but on-demand capacity is currently
  `RESOURCE_EXHAUSTED`; all Nebius instances are deleted, so no charge runs.
- Next options: (a) retry Nebius L40S later / use H100 for the 256-token
  agent eval, (b) skip further eval and work on real capability (data,
  model size, or SFT objective), since exact match is 0 at both 64 and 256.
- **Chosen next branch (2026-12-07 12:10 UTC)**: a broader Python code SFT
  corpus. `research/build_code_sft_v2.py` mixes 7,800 filtered CodeFeedback
  Python instruction/code pairs with the 732 MBPP rows -> `data/code_sft_v2`
  (8,532 train / 200 valid). The model's failure is not truncation: at a fixed
  512-token budget it writes complete but logically wrong functions.
- Training: full fine-tune from the verified `tmp/final_6b` pretrain
  checkpoint, 8,000 steps, lr 5e-6, seq 512, batch 1 on the local RTX 3050
  (free); output `tmp/sft_v2_8k`. The 1-step smoke passed (base loss 0.5844 ->
  control 0.5771 on the 24-row valid set).
- **Training result (2026-12-07 11:20 UTC)**: 8,000/8,000 steps, train loss
  0.6267 (last logged 0.3605), valid loss **0.5844 -> 0.3271**; checkpoint
  `tmp/sft_v2_8k/model.pt` is 1,188,495,487 bytes, 173 tensors,
  297,113,600 params, **0 nonfinite**. Exact match on the 24-row valid sample
  is still 0 (not the metric that matters).
- **First functional signal (2026-12-07 12:35 UTC)**: the 8k CodeFeedback
  checkpoint generated 82 MBPP answers at fixed 512 tokens: exact 0,
  compile 77/82, expected function 82/82. Running the real MBPP assertions in
  the VMware Ubuntu sandbox gives **5/82 pass** (`mbpp_741, 811, 821, 127,
  377`), 5 syntax failures, 72 semantic failures.
- **Paired baseline (2026-12-07 12:55 UTC)**: the old MBPP-only SFT
  checkpoint through the identical fixed-512 + VM-test pipeline is
  **7/82 pass** (compile 74/82, 8 syntax). So the broader CodeFeedback corpus
  did **not** improve task pass; it slightly regressed (7 -> 5) while compile
  improved (74 -> 77). The 5/82 is not a capability gain. Evidence:
  `research/results/sft_old_2000_mbpp82_*` vs
  `research/results/sft_v2_8k_mbpp*`.
- **Repair branch (2026-12-07 12:00 UTC)**: the SFT prompts always say
  `Test failure: none`, while the dense controller shows the real last error.
  `research/build_mutation_repairs.py` makes compiling-but-wrong MBPP
  variants; `research/run_mutation_tests.py` runs them in the VM and writes
  `(buggy + tests + failure) -> canonical` rows. 685 real-failure rows were
  produced from 730 variants (`data/repair_sft`, mixed 50/50 with the 732
  MBPP rows). A 3,000-step repair fine-tune from the old 7/82 SFT is running
  locally (`tmp/sft_repair_3k`).
- **Repair training result (2026-12-07 12:44 UTC)**: 3,000/3,000 steps,
  valid repair exact **1/16 -> 8/16** (+0.4375), loss 0.2168 -> 0.0656.
  Checkpoint `tmp/sft_repair_3k/model.pt`: 173 tensors, 297,113,600 params,
  **0 nonfinite**. The held-out 72-task repair A/B (old SFT vs repair) is
  generating now; this is a repair-set result, not yet a Gate 2 claim.
- **Repair A/B result (2026-12-07 13:02 UTC)**: on 72 held-out MBPP tasks
  mutated to real failures, the repair model passes **13/72** vs **7/72** for
  the old SFT (+6; compile 66 vs 60, syntax 6 vs 12). It gains 8 tasks
  (`287, 377, 477, 497, 517, 821, 831, 941`) and loses 2 (`107, 257`).
  Evidence: `research/results/repair_72_*` and `old_repair_72_*`. This is the
  first paired held-out functional gain, on repair prompts; the OOD agent-loop
  controller eval is the next test.
- **Repair OOD result (2026-12-07 13:10 UTC)**: the Nebius L40S controller
  eval at `--max-new 512` on MBPP 11-40 gives **0/30 for all three**
  checkpoints: old SFT, 8k SFT and repair SFT (valid 30/30, clean 30/30,
  patch 28, tool gate pass). The 13/72 synthetic-repair gain does **not**
  transfer to the agent-loop OOD task. `release_6b_gate.py` on the repair
  JSON: task pass delta 0, `coding_capability_claim: NOT SUPPORTED`; 2-of-3
  seed rule unmet. Nebius instance deleted; `INSTANCES 0`.
- Next branch: the repair data is synthetic mutations, while the controller
  feeds back the model's **own** errors. Build a self-repair set from the
  model's wrong MBPP-train solutions (generate, test in the VM, keep the real
  failures) and fine-tune on that. This is the closest match to the agent
  loop; capacity/model-scale work is the fallback if self-repair also fails
  OOD.
- **1.5B branch (2026-12-07 13:20 UTC)**: the 287M model is capacity-limited
  on OOD MBPP (0/30 for three SFT variants). The controller already supports
  `--code-backend hf`; a Nebius L40S instance
  (`computeinstance-e00n8q9jsgjcq9kv2p`, IP 89.169.112.222) is running the
  **zero-shot 1.5B** as the code backend at max-new 512, output
  `two_model_eval_15b_hf_512.json`. If zero-shot is non-zero, the next step is
  a code LoRA on the 1.5B (`research/train_sft_lora.py`) and a fused
  controller eval.
- **Model soup (2026-12-07 13:30 UTC)**: averaging the old MBPP-only SFT and
  the 8k SFT 50/50 gives **8/82 pass** (compile 80/82), the best single 287M
  result (old 7/82, new 5/82; oracle union 10/82). Evidence:
  `research/results/soup_mbpp82_*`. This is an in-distribution ensemble
  result, not an OOD/Gate 2 claim.
- **1.5B zero-shot result (2026-12-07 14:04 UTC)**: fresh 0/6, MBPP **0/30**,
  valid 30/30, clean 30/30, patch 28, tool gate pass. The base 1.5B is not a
  code model; zero-shot does not solve OOD MBPP.
  `research/results/two_model_eval_15b_hf_512.json`.
- **1.5B code LoRA (2026-12-07 14:20 UTC)**: `--code-base` was added to the
  controller so the tool policy (1.5B + tool adapter) and the code policy
  (merged 1.5B code model) can differ. The LoRA trains on the combined 9,949
  code+repair rows (18.46M trainable params, ~1.4k tok/s on the L40S, 600
  steps ~13 min), merges to `/workspace/code_15b_merged`, then runs the
  MBPP 11-40 + fresh-6 controller eval at max-new 512. Output
  `two_model_eval_15b_lora_512.json`; the instance is deleted only after the
  upload.
- **600-step LoRA result (2026-12-07 14:35 UTC)**: fresh 0/6, MBPP **0/30**,
  valid 30/30, clean 30/30, patch 28, tool gate pass. The 600-step adapter
  (~0.5 epoch, 1.1M tokens) does not change OOD task solving. A 2,500-step
  run (~2 epochs) is training on the same L40S; `two_model_eval_15b_lora2k_512.json`
  is the next result.
- **2.5k LoRA result (2026-12-07 15:46 UTC)**: 2 epochs (3.9M tokens, loss
  ~0.11-0.18), merged, then the same OOD eval: fresh 0/6, MBPP **0/30**,
  valid 30/30, clean 30/30, patch 28, tool gate pass. Training length is not
  the blocker. Nebius instance deleted; `INSTANCES 0`.
- **Conclusion (2026-12-07 15:50 UTC)**: every available variant (287M old,
  8k, repair, soup; 1.5B zero-shot, 600-step and 2.5k-step code LoRA) is
  **0/30 on OOD MBPP 11-40**. The current line cannot support a Gate 2
  capability claim or 4.3.0. Next options: (a) use a code-specialized base
  (e.g. a code-pretrained 1.5B/7B) as a reality check/teacher and distill into
  Atom Zero, or (b) a larger code-focused pretrain with a code-aware
  tokenizer. Both are new branches, not incremental SFT.
- **Code reality check (2026-12-07 15:55 UTC)**: a Nebius H100 runs
  **Qwen2.5-Coder-1.5B-Instruct** as the code backend with the same tool
  policy and MBPP 11-40 + fresh-6 protocol (`nebius/run_code_reality.sh`,
  output `two_model_eval_qwen25coder15b_512.json`). If it passes, the task and
  protocol are solvable and the model can act as a verifier-filtered teacher
  for distillation into Atom Zero; if it also gets 0/30, the harness/prompt
  needs fixing before any model conclusion.
- **Pytest root cause (2026-12-07 16:55 UTC)**: every GPU eval script omitted
  `pytest`, so the controller's `python -m pytest test_buggy.py -q` failed on
  every task; all OOD **pass counts (0/30) are invalid**. valid/clean/patch
  still passed because they do not run pytest. In-distribution 82 and repair
  72 results used the VM runner (direct assertions, no pytest) and stand.
  `pytest` was added to all eval scripts (`1f5bf4d`, `f8cb315`); a pipeline
  workspace with the correct Qwen `freq_element` now gives `1 passed`.
- **Corrected re-tests (2026-12-07 17:15 UTC)**: Qwen2.5-Coder-1.5B
  `--policy pipeline` gives fresh 5/6, MBPP 8/30 (harness valid). The 287M
  `--policy dense-pipeline` re-tests give old **1/30**, 8k **1/30**, repair
  **0/30**, soup **2/30**; the earlier 0/30 rows were the missing-pytest
  artifact. The soup is the best single 287M but the delta is small; no
  release and no 2-of-3 claim.
- **Teacher distillation started (2026-12-07 17:20 UTC)**: a Nebius H100
  (`computeinstance-e00fz9s3j0rq5401k1`, 89.169.127.49) runs Qwen2.5-Coder-1.5B
  on the 732 MBPP train prompts with 4 samples each (`teacher_generate.py`,
  `--max-new 512`). Next: VM verifier filter, `build_distill_sft.py`, 3,000-step
  287M fine-tune, then the corrected OOD dense-pipeline eval and 2-of-3 seeds.
- **Repair-specific A/B (2026-12-07 12:05 UTC)**: 82 held-out eval tasks were
  mutated the same way; the VM kept 72 that fail with real errors
  (`tmp/repair_eval_prompts.jsonl`). After training, the old SFT and the
  repair checkpoint will both generate on these 72 prompts at fixed 512
  tokens and run the MBPP tests, giving a direct repair pass delta.
- Cloud recheck relaunched on Vast **64571427** (host 7517081, Ireland,
  `runtime` image) after the first host stalled in image pull; same
  `max-new 512` MBPP 11-40 + fresh-6 protocol.
- **Vast image-pull stall (2026-12-07 12:17 UTC)**: 64571427 never created a
  container after 15 minutes; destroyed it (`INSTANCES 0`). The OOD controller
  eval is deferred until a host with a cached image or Nebius L40S capacity is
  available. Local repair/soup evaluations do not depend on it.
- **Nebius L40S OOD eval (2026-12-07 12:49 UTC)**: after fixing the image's
  torch/CUDA mismatch (torch 2.7.0+cu128), the 8k SFT checkpoint gave fresh
  **0/6**, MBPP **0/30**, valid 6/30, clean 6/29, patch 3/28, tool gate
  **pass**. Raising `--max-new` from 128 to 512 did not produce an OOD task
  pass; Gate 2 still has no coding-capability improvement.
  `research/results/two_model_eval_6b_sft_v2_512.json`.
- The repair checkpoint (`atom-zero-6b-v6-ms-vast-sft-repair-3k`) is being
  uploaded for the same Nebius controller eval; the local 72-task repair A/B
  is generating in parallel.
- Cloud recheck prepared: `vast/run_eval_sft_v2.sh` downloads the uploaded
  `atom-zero-6b-v6-ms-vast-sft-v2-8k` checkpoint, runs the controller eval at
  `--max-new 512` on the excluded MBPP 11-40 split (the true out-of-distribution
  test) and the fresh six, uploads
  `two_model_eval_6b_sft_v2_512.json`, then destroys the instance. The 5/82
  local passes are held-out rows from the same task ranges; only the cloud
  MBPP 11-40 eval can support a Gate 2 improvement claim.

## Post-run (free-first)

| UTC | Job | Automation |
|---|---|---|
| 06:30 | Gate 2 SFT JSON check; Gate 3 report if both JSONs exist | `aut_24f07cb0b0015uOL2Fi3Wge17F` (fired) |

- Kaggle kernels: `kaggle/final_eval_6b`, `kaggle/final_sft_6b` (private T4,
  dataset-mounted checkpoint). Both were still QUEUED after hours, so the
  Vast fallback was used; the free kernels remain available.
- Dataset prep: `scripts/prepare_kaggle_final.py` puts `model.pt` at the
  dataset root and verifies step=190,600 + finite state before upload; the
  kernels glob `**/model.pt`. The Kaggle CLI skips directories by default.
- Vast fallback scripts: `vast/run_eval_6b.sh`, `vast/run_sft_6b.sh`.
- Vast image fixes: uninstall broken torchvision (`a402eeb`), pin
  `peft==0.13.2` for torch 2.4 (`a50074f`), and reduce the tool adapter
  config to standard LoRA keys (`d1fa470`). With these, Gate 1 ran and
  uploaded its JSON.
- Gate 1 evidence: `research/results/two_model_eval_6b_final.json`
  (sha256 `30300519...`).
- Gate 3 must wait for the Gate 2 JSON; no release/ASI claim.

## Notes

- HF private storage is ~34GB after the cleanup; the Storage Box has the
  Modal 27.4k and 50k archives.
- `data/mbpp_code_sft` (732 train / 82 eval) is force-added to git; a fresh
  clone contains it. CPU and RTX 3050 CUDA 1-step SFT smokes passed.
- 87,000 / 68,800 / 65,600 checkpoints remain on HF; the final is
  `-vast-190600`.
