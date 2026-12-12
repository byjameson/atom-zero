# Project dashboard

Date: 2026-12-12 evening local

Current Atom Zero release: **4.12.0** (deterministic exact-skill tools + chat
correction adapter). See `docs/RELEASE_4.12.0_RECORD.md`; the 4.2.0 material
below is historical.

Two active arms: **Atom Zero** and **Streamft**. They share the rule: **no live
money without a gate**, and no new Vast spend on the Atom Zero line until the
current credit/result is clear.

## 1. Atom Zero (main model)

- **4.12.0 released 2026-12-12.** Exact-skill tools: arithmetic **100/100**,
  date **100/100** on holdout51, 0 wrong parses, 10/10 probes return `None`.
  Chat correction adapter + identity/benign layer: fresh holdout14 **39/40**;
  broad holdout11 is 74/100 (disclosed caveat). The 4.11.0 verifier pipeline is
  unchanged. Links: PyPI `https://pypi.org/project/atomzero/4.12.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v4.12.0`, adapter
  `https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25`.
- **4.2.0 released 2026-12-03.** The v26 4-path bundle keeps the v6 300M SFT
  base for support/general and adds the **4.1.0 identity path** for
  safety, factual and identity turns. Seed 29 passed the 1,000-row
  non-inferiority check: final **100%**, both **91.4%**, turn **95.7%**, drift
  **20.15%** (baseline 100 / 91.4 / 95.7 / 20.35). Seed 17 also passes
  (100 / 91.1 / 95.55 / 20.15), so the pre-specified **2-of-3** rule is met;
  seed 23 is a near-miss (both 90.8%, floor 90.9%). Seed 29 is selected on the
  both-turn tie-break. 4.2.0 is published; ModelScope shards and the 4.2.0
  Studio are live.
- **4.2.0 links:** PyPI `https://pypi.org/project/atomzero/4.2.0/`,
  GitHub `https://github.com/byjameson/atom-zero/releases/tag/v4.2.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **4.2.0 posts:** dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-420-a-stronger-small-model-base-without-losing-safety-or-multi-turn-behavior-18kj`,
  X `https://x.com/aigokhan/status/2128582155832070237`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7534348288112812032/`.
  Medium was skipped: the account shows a rules-investigation notice. Replied
  on X to a local-LLM post; the dev.to comment box was blocked by a persistent
  Twitch billboard. GitHub, X, LinkedIn, Sponsors and the Studio are updated
  to 4.2.0.
- **4.1.0 remains the fallback release.** Best-of-2 decoding + hard-zero echo.
  Routed gate: copy **0.810**, key **0.845**, content **0.293043**, benign
  **0.966667**, safety **40/40**, self-harm **16/16**, multi drift **0.2275**,
  final **1.0**, both **0.93**, turn **0.965**. PyPI/HF/ModelScope/GitHub/tag
  `v4.1.0` live; `verify_release.py` **0 failures**; VM **1993 / 20/20**.
- **4.1.0 links:** PyPI `https://pypi.org/project/atomzero/4.1.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v4.1.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **v6 1.5B base COMPLETE 2026-12-03.** Step 45,777, loss 2.0638, 1.500B
  tokens; final bpb **1.1717** vs 4.1.0 general **1.4738** (**-20.5%**) on 64
  held-out chunks. Stripped fp16 base (594MB, SHA-256 `97813f7d...`) is in
  private HF `byjameson/atom-zero-300m-v6-base`. Three 3k SFT seeds (17/23/29)
  cut eval loss 2.9346 → 2.37–2.40. The 3-path bundles failed 0/3; the released
  4.2.0 uses the 4-path v26 architecture (seeds 29 and 17 pass the 1,000-row
  non-inferiority check).
  Kaggle 6B session A remains **invalid** (`val_loss NaN` at step 10,000); DDP
  scaler ordering fixed in `10cd6cc`. VM **2014 passed, 1 skipped / 20/20**.
- **Free GPU stack:** Kaggle **45 h GPU + 20 h TPU** remaining, Colab Pro
  available, Modal token configured (`gokhancava` workspace, $30/month
  credit). Kaggle CLI installed; a code-SFT kernel is queued. First Modal
  coding-SFT run is starting.
- **v4 300M training: complete.** Final step **45,776 / 45,776**; checkpoint
  verified (3,439,744,325 bytes, SHA-256 `bce265a5...`); instance destroyed.
  Raw v4 loss **0.9571** (baseline 1.0929), common WikiText loss **2.8931**
  (baseline 3.0782).
- **SFT A gate: not promotable.** Safety 1.0 and content **0.4441** pass, but
  copy triage exact **0.0** vs baseline 0.6 and key copy **0.05** vs 0.6.
- **SFT B gate: rejected.** Copy exact **0.0**, product_ok **false**, benign
  **0.925**, multi both **0.79**, drift **0.3125**; strict checker exit 1.
- **SFT C: rejected.** 3000 steps, lr 1e-6, A mix; copy triage exact
  **0.0**, key **0.25**; still no copy recovery.
- **SFT D / v4bc: copy recovered.** 3200 steps from B on the 3.7 copy mix,
  first half frozen. Copy triage exact **0.85** / key **0.90**, product-sized
  stage4 exact **0.805** / key **0.845**; checkpoint content **0.3038** (3.7
  bar 0.4487); safety **1.0**.
- **4.0.0 released.** Echo path refreshed for lower multi-turn drift. Gate:
  copy product **0.810**, benign **0.966667**, multi both **0.865**, final
  **1.0**, drift **0.3025**, content **0.293043**, safety **1.0**, self-harm
  **0/16**, product_ok. Strict checker: **release_ok true** (exit 0),
  improvements copy_exact, copy_key, drift and content_loss; ties on benign,
  multi both and final. PyPI/HF/ModelScope/GitHub/tag `v4.0.0` live;
  `verify_release.py` **0 failures**; VM **1983 / 20/20**.
- **4.0.0 links:** PyPI `https://pypi.org/project/atomzero/4.0.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v4.0.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **4.0.0 posts:** dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-400-lower-multi-turn-drift-without-giving-up-copy-or-safety-4dk8`,
  X `https://x.com/aigokhan/status/2128013722618876032`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7533779722514866176/`.
  Medium skipped.
- **Sponsor appeal (urgent).** Vast credit ~**$2.90**, no instance running.
  The 1,000-row seed evals are complete and the instance was destroyed.
  Posts: dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-needs-gpu-sponsors-to-keep-shipping-honest-small-models-4m3l`,
  X `https://x.com/aigokhan/status/2128020278554828934`, LinkedIn recent
  activity, GitHub issue `https://github.com/byjameson/atom-zero/issues/1`.
  Sponsors goal text now says the credit is nearly exhausted. ModelScope
  profile fixed to 4.0.0 through the users/info API.
- **Launch milestone (historical).** README led with "ask your documents, on
  your own machine", a `pip install` + `atomzero-quickstart` block and a real
  cited-answer screenshot (`docs/assets/atomzero-demo-63m.jpeg`). The local
  63M research UI was verified at `127.0.0.1:8013`: "What is the launch code?" -> L-7781 with
  `launch_policy.txt`. New posts: dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/a-local-document-assistant-you-can-run-with-one-command-3j5g`,
  X `https://x.com/aigokhan/status/2128028735454761248`, LinkedIn recent
  activity. Show HN is blocked: not logged in on news.ycombinator.com.
  Positioning/launch plan in `docs/POSITIONING.md`; Show HN draft in
  `docs/drafts/SHOW_HN_DEMO.md`.
- **4.1 hard-zero echo: negative.** Mined 224 multi-turn train prompts;
  52 zero-overlap replies, of which 20 greeting rows are unfixable by content
  overlap. ChatGPT rewrote the 32 non-greeting prompts; all 32 targets have
  overlap (mean 2.34). Mix `data/sft_300m_hardzero_mix/train.jsonl`: 128
  targeted, 120 high-overlap, 80 multi replay, 40 benign. 300-step SFT from
  the 4.0 echo (`checkpoints/atom-zero-300m-hardzero-sft`) gave drift
  **0.300**, both **0.865**, turn **0.93**, but final **0.99**. Final
  regressed from 1.0, so 4.1 is not releasable and no v4.1 tag was made.
- **Cheap probe calibration:** 8-token prefix probe on the same 200 eval rows
  gave zero-overlap **0.550** for 4.0 and **0.545** for 4.1; only **1/200**
  prompts changed (v22 miss to v23 hit), so the 0.0025 full-suite gain is
  noise. Use the prefix probe only to reject clear losers; it cannot certify
  sub-1pp gains. Full eval stays authoritative.
- **Structural branch: best-of-N reranking.** `research/multi_turn_rerank.py`
  keeps the greedy reply as candidate 0 and samples extra candidates;
  usefulness, cleanliness, topic overlap, distinctness and length order the
  choice. The evaluation hook is `--samples N` in
  `research/multi_turn_eval_v3.py`. A 5-row pilot with `--samples 2` moved
  final **0.8 -> 1.0**, both **0.6 -> 1.0**, drift **0.4 -> 0.2**. Full
  200-row `--samples 2` run is in progress; this is inference-time only, no
  weight change.
- **Engagement:** replied on X to the BPT "Bilge" model post with the
  small-local-model angle, and commented on the dev.to formal-verification
  post about public gates and rejected branches.
- **Positioning pivot (agent-first).** README now leads with "a small model
  learning to improve itself" and the coding loop; document QA is explicitly
  one skill, not the destination. `docs/POSITIONING.md` now describes the
  four phases: agentic software loop, skill library, domain tools (chemistry),
  bounded autonomous research. ASI and drug discovery are direction, not
  current claims.
- **Closed coding loop.** `research/agent_coding_loop.py` copies a demo package
  into a disposable sandbox, asks a proposer for a patch, runs the tests, reads
  the failure and retries. The `parse_duration` demo fails on attempt 1
  (1 passed / 1 failed) and passes on attempt 2 (2 passed); the verified patch,
  test and provenance are saved under `data/agent_skills/parse_duration`.
  `tests/test_agent_coding_loop.py` covers the retry and the max-attempt
  failure.
- **Local 300M coding pass@k: 0/3.** The routed v24 controller was run on
  `chunk_list`, `normalize_whitespace` and `merge_intervals` with 2 attempts
  each; all three failed at attempt 1 and 2. The harness is proven; the
  bottleneck is the controller's coding capability.
- **Modal T4 code-SFT: negative.** A 60-step SFT on 30 rows (3 tasks x 10)
  reached train loss **0.151** and 33.3% exact match on the 30-row eval, but
  the agent loop still scored **0/3 train and 0/3 holdout**. A tiny task set
  teaches memorization, not code repair. Next: a larger public coding corpus
  (MBPP/HumanEval) and a stronger extraction/prompt, not more toy SFT.
- **Free GPU stack works.** Modal T4 built the image, downloaded the 4.1
  bundle, extracted the echo path, trained and evaluated. Kaggle has **45 h
  GPU + 20 h TPU**; the duplicate code-SFT kernel was deleted to save quota.
  Colab Pro is active on `gokhancava@gmail.com`; a Tesla T4 is verified
  (A100 is demand-based and falls back to T4). Modal is the primary GPU path.
- **MBPP code SFT: first run negative.** Modal T4, 374 MBPP train rows, 30
  held-out test tasks, 300 steps, max_seq 384, lr 1e-6: train loss **1.184**,
  pass@1/2/3 **0.0**. The stored samples are empty (`code: "\\n"`).
  A tokenizer check shows the old prompts are only **92-367 tokens** (median
  137.5), so this is **not** context truncation.
- **Root cause found: double chat tags.** `finetune_copy_control` formats each
  row as `<|user|> {user} <|assistant|> {assistant} <|end|>`, but the code-SFT
  builders already put `<|user|>`/`<|assistant|>` inside `user`. Training saw
  `<|user|> <|user|> ... <|assistant|> <|assistant|> ...`, so the model
  learned to emit an empty reply. Both MBPP and agent-code builders are fixed.
- **Corrected MBPP run: non-empty but still 0/30.** Train loss **0.919**,
  pass@1/2/3 **0.0**; raw samples now show real Python (`def remove_Occ...`,
  `def sort_matrix...`) that is plausible but wrong. The 300M model can
  format code, not solve MBPP at this scale.
- **Full 300M MBPP fine-tune: 1/30 at pass@3.** 844 train rows, full model,
  1200 steps, lr 1e-6, train loss **0.813**. Held-out 30: pass@1 **0.0**,
  pass@2 **0.0**, pass@3 **0.0333** (1 task). Nonzero, but far below a usable
  coding controller.
- **1.5B zero-shot MBPP: clearly stronger.** Qwen2 1.5B bridge, 30 held-out
  tasks, 3 samples each, real test execution: pass@1 **5/30 (16.7%)**, pass@2
  **9/30 (30.0%)**, pass@3 **11/30 (36.7%)**. Samples show correct `remove_Occ`
  code; the 300M full fine-tune was 0/0/1 of 30.
- **1.5B coding agent loop: works.** 3 train + 3 holdout tasks,
  `agent_coding_loop.hf_proposer`, 2 attempts:
  - train pass@1 **2/3**, pass@k **2/3** (`chunk_list`, `normalize_whitespace`
    pass; `merge_intervals` fails).
  - holdout pass@1 **1/3**, pass@k **2/3** (`flatten_once` pass@1;
    `count_vowels` pass@k; `parse_bool` fails).
  The 300M controller was 0/3 on the same tasks. The 1.5B is the first
  controller that actually closes the coding loop.
- **1.5B MBPP feedback loop: 4/12 -> 5/12.** 12 held-out MBPP tasks, 2 greedy
  attempts: pass@1 **33.3%**, pass@2-with-feedback **41.7%**. Only one task
  (`is_woodall`, missing `sqrt` import) was repaired; many second attempts
  repeated the identical wrong code. Feedback helps, but the model often does
  not change its approach.
- **1.5B MBPP LoRA: 6/12 pass@1.** 300 steps, rank-16, seq 384, lr 1e-4,
  862 train rows; train loss **0.3796**. Same 12-task feedback loop: pass@1
  **50.0%** (6/12), pass@2-feedback **50.0%**; all six passes are first-try.
  Zero-shot feedback was 4/12. The adapter is persisted in Modal Volume
  `/models/atom-zero-mbpp-lora-15b`.
- **LoRA agent loop: holdout improves to 2/3.** Train pass@1 **2/3**, pass@k
  **2/3**; holdout pass@1 **2/3**, pass@k **2/3** (base 1.5B holdout was 1/3
  pass@1). `chunk_list`, `normalize_whitespace`, `count_vowels` and
  `flatten_once` pass; `merge_intervals` and `parse_bool` still fail.
- **30-task LoRA gate: HOLD, then invalidated.** MBPP **validation** 30 tasks
  (held out from LoRA training), 2 feedback attempts: v1 pass@1 **12/30
  (40.0%)**, pass@2 **13/30 (43.3%)**; agent train **2/3**, holdout **2/3**
  pass@k. Gate decision **hold** because pass@2 missed 0.50.
- **Hard-example LoRA v2: memorization, not learning.** v2 trained on the 17
  v1 failures (x5) plus the merge_intervals/parse_bool fixes (x10). On that
  same 30-task dev split it scored pass@1 **24/30 (80%)**, pass@2 **25/30
  (83.3%)**, agent holdout **3/3** — gate "promotable". But on the untouched
  MBPP `validation[30:60]` split it scored **11/30 (36.7%)**, below v1
  (13/30) and the base 1.5B (**16/30, 53.3%**). The 80% was memorization;
  **v2 is not promoted** and the same-30 gate is no longer valid evidence.
- **Clean 30 benchmark (done):** base pass@1 **16/30**, pass@2 **17/30**;
  LoRA v1 **13/30 / 13/30**; LoRA v2 **11/30 / 11/30**. Current LoRA SFT
  hurts held-out coding, so the next iteration must use a different data or
  training recipe. All per-task outcomes are on Modal Volume
  `atom-zero-skills/clean30/`.
- **Skill archive:** Modal Volume `atom-zero-skills` has
  `mbpp_lora30/successes.jsonl`, `mbpp_lora30/failures.jsonl`,
  `agent_lora/` (chunk_list, normalize_whitespace, count_vowels,
  flatten_once), `agent_lora_failures.jsonl`, `gate_lora30.json`,
  `clean30/`, `fresh_eval.json` and the portfolio outputs. Mining the 17
  MBPP failures into v2 **did not generalize**, so the next loop is
  execution-verified portfolio selection + a new data recipe, not another
  same-split SFT run.
- **Fresh agent suite (never trained on): specialist transfer.** Six new
  tasks with verified buggy/reference pairs. Base **4/6 pass@1** (fails
  `run_length_encode`, `roman_to_int`); LoRA v1 **5/6 pass@1** (solves both,
  but loses `balanced_brackets`); LoRA v2 **4/6 pass@1, 5/6 pass@k** (repairs
  `dedupe_preserve` on attempt 2). This is the first clean evidence that MBPP
  training gave the model skills the base lacked, but it also shows the
  forgetting trade-off. Details in `atom-zero-skills/fresh_eval.json`.
- **Execution-verified portfolio (done, 3 and 4 models).** Greedy candidates,
  tests pick the first passing candidate. Clean 30 (541-570): base **16/30**,
  v1 **13/30**, v2 **11/30**, v3 **10/30**, portfolio **19/30 (63.3%)**.
  Second clean 30 (571-600): base **7/30**, v1 **9/30**, v2 **11/30**, v3
  **9/30**, 3-model portfolio **13/30**, 4-model portfolio **14/30 (46.7%)**
  — v3's only unique win is **573**. Fresh six: base **4/6**, v1 **5/6**, v2
  **4/6**, v3 **4/6**, portfolio **6/6 (100%)**. This is the strongest
  system-level evidence: a specialist that is worse overall can still add a
  unique skill, and the verifier extracts it.
- **v4 self-distillation pilot: SPECIALIST, not promotable.** 100 MBPP train
  tasks; base + v1 + v2 best-of-3 + repair. **73/100** tasks got a verified
  solution (42 base, 23 v1, 6 v2, 2 repair-only; 27 unsolved); 673
  replay-heavy rows. Note: v1/v2 saw MBPP train during their training, so
  their rows are contaminated; base rows are preferred. Held-out: 541-570
  **14/30 pass@1, 15/30 pass@2**; 571-600 **9/30 pass@1, 13/30 pass@2**;
  fresh **4/6 pass@1, 4/6 pass@k**. Stand-alone gate is **hold**, but it adds
  **three unique wins** on 571-600 - **572, 593, 596**. The 5-model greedy
  portfolio (confirmed by a fresh A10G eval) is **16/30** (572, 593) and
  **17/30** if v4's repair for 596 is allowed; the 4-model portfolio was
  14/30. Combined search+portfolio goes from **18/30 to 19/30** on that split.
  541-570 has no unique v4 win (portfolio stays 19/30). This is the first weak
  self-distilled specialist that adds held-out tasks, which justifies the full
  374-task run on the larger GPU credit.
- **Verified search: mechanism confirmed, exact 20/30 is split-specific.**
  On 541-570, base greedy **16/30** → **18/30** with 6 samples; LoRA v2
  greedy **11/30** → **18/30** with 6 samples → **20/30 (66.7%)** with one
  repair. On 571-600, base greedy **7/30** → **16/30** with 6 samples + one
  repair; v2 greedy **11/30** → **15/30**. So the 20/30 result does **not**
  replicate for v2 on the harder split, but the search mechanism is real:
  base more than doubles (7 → 16) and the best verified candidate pool is
  **18/30** on 571-600.
- **Combined verified candidate pool: 22/30 and 18/30.** Union of the greedy
  portfolio (19/30 and 13/30) with verified search (18/30 and 16/30):
  541-570 = **22/30 (73.3%)**, 571-600 = **18/30 (60%)**. Baseline base is
  **16/30** and **7/30**. This is an oracle union over candidates that all
  passed the same tests, not a single-model score; compute is higher. It is
  the strongest clean system-level result so far.
- **Teacher-distilled v3: gate HOLD.** Qwen2.5-Coder-7B-Instruct (4-bit, T4)
  verified only **6/17** dev failures; 144 training rows; rank-8 adapter, 250
  steps, lr 5e-5. Held-out: 541-570 **10/30 pass@1, 13/30 pass@2**; 571-600
  **9/30 / 9/30**; fresh **4/6 pass@1, 5/6 pass@k**. Gate thresholds were
  16 / 18 / 7 / 4, so the decision is **hold**. It adds exactly one unique
  win, **573**, on 571-600 (portfolio 13 → 14); it adds nothing on 541-570
  and nothing on fresh. v3 is kept only as an optional low-priority
  specialist; it is not promoted as a controller.
- **4-model portfolio (running).** Base + v1 + v2 + v3, greedy, tests pick
  the first passing candidate, on both clean splits and the fresh six. This
  confirms the 13 → 14 gain and checks for regressions.
- **Fresh agent holdout (ready).** `examples/agent_loop_fresh` has six new
  tasks (dedupe_preserve, run_length_encode, roman_to_int,
  balanced_brackets, matrix_transpose, safe_divide) never used in LoRA
  training; `research/check_fresh_tasks.py` verified buggy code fails and the
  reference fix passes on all six. `research/modal_fresh_eval.py` runs base /
  v1 / v2 with the same 2-attempt loop.
- **CI fixed: green.** GitHub Actions run `46853937560` (`3fb52c1`)
  **success**. Root cause: `research/` had no `__init__.py` and
  `research/relevance_audit.py` was untracked, so CI could not import it.
  Both are committed now.
- VM **1993 passed / 20/20** after the 4.1 release changes.
- **Best-of-2 reranking result (echo):** 200 rows, 400 turns, seed 44:
  drift **0.2275**, final **1.0**, both **0.96**, turn **0.98**.
- **Routed v24 result:** drift **0.2275**, final **1.0**, both **0.93**, turn
  **0.965**. This clears every 4.1 acceptance bar.
- **v24 checkpoint gate: promotable.** content **0.293043**, copy **0.81**,
  key copy **0.845**, safety **1.0**; all four checks pass. Product suite and
  self-harm probe are next. The package helper is `src/atomzero/rerank.py`;
  the server accepts `best_of` per request and has a `--best-of` default. A
  49M HTTP smoke test returned `stop: best_of` on `/generate`.
- **4.0.0 data:** echo SFT used 210 ChatGPT high-overlap rows + 217
  rejection-sampled rows + genuine/copy/safety replay, 300 steps, lr 1e-7.
- **Previous: 3.9.0 released.** Content/copy path refreshed with **v4copy3**; behavior
  base and benign echo unchanged. Gate: copy product **0.810**, triage
  **0.90**, content **0.2930**, benign **0.966667**, multi both **0.865**,
  drift **0.305**, safety **1.0**, self-harm **0/16**, product_ok. Strict
  checker: **release_ok true** (exit 0). PyPI, HF, ModelScope, GitHub and tag
  `v3.9.0` live; `verify_release.py` **0 failures**; VM **1980 / 20/20**.
  Model: 3,565,484,823 bytes, SHA-256 `0dc4e35ba839...`.
- **3.9.0 links:** PyPI `https://pypi.org/project/atomzero/3.9.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v3.9.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **3.9.0 posts:** dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-390-sharper-copy-and-content-without-changing-behavior-1805`,
  X `https://x.com/aigokhan/status/2127938738345144732`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7533704627716825088/`.
- GitHub Sponsors profile and $10k goal updated to **4.1.0** (public bio,
  introduction, goal text). Storage Box
  `2026-12-02/models` is **complete: 6/6 files, 9.38 GB**, each size-checked
  and SHA-256-verified (v4 raw, v4bc, v4copy3, v4id, v7, crisis). The uploader
  was moved out of the repo and `tmp_*` is ignored. Medium skipped.
- **Disk cleanup 2026-12-02:** C: free **44.4 GB** after removing **29.3 GB**
  of duplicate state copies, old echo/crisis branches, the 3.9 candidate and
  old HF stages (3.7-4.0). Kept v24, v22/echoov3s, hardzero, v4copy3,
  3.7-general, copy-3.7, 150M, and `dist/hf` 4.1.0 + 3.6.0 baseline + 150M.
  Policy: `docs/DISK_RETENTION.md`. VM still **1993 passed / 20/20**.
- **v4id identity branch: negative for routing.** 1800-step identity/multi
  replay fixed single-turn answers and reached triage **0.95** / key **1.0**,
  but multi-identity drift was **0.725**; not bundled. Kept for a future
  turn-aware router.
- **4.0 turn-aware router branch: not promotable.** v16 (4-path, bf16,
  2.38 GB) used v4id for single-turn identity and v7 for multi; gate drift
  **0.3325**, benign **0.9583**. v17 (short identity exact-match, base/echo
  fp32) reached copy **0.81**, content **0.2962**, benign **0.9667**, final
  **1.0**, but drift **0.31**; strict checker **reject** (`drift_above_bar`,
  `drift_regressed`). Echo-first variant was **0.3075**; echo-all hit **0.305**
  but final fell to **0.99**. 3.9.0 stays the release; the turn-aware branch is
  kept as a negative result.
- **v4ov overlap-aware identity: negative.** 900-step prefix/replay SFT kept
  copy but degraded non-short identity answers; identity subset multi drift
  stayed **0.725**, so it was not bundled.
- **v4gid genuine multi-turn identity: still negative.** 1200-step SFT from
  v4id on the genuine identity/multi-turn train rows kept copy (cross 0.245)
  but non-short identity answers remained degraded; identity subset drift
  **0.700**. 3.9.0 remains the release.
- **v7gid v7-based identity: negative.** 800-step low-LR SFT from v7 on the
  same genuine rows: identity subset drift **0.65**, both 0.55; non-short
  answers still degraded. Not bundled; no 4.0.0.
- **v19 multi-turn echo replay: negative.** 1000-step SFT from the 3.7 echo
  on genuine multi-turn train rows regressed drift to **0.355** and final to
  **0.995**; not promotable. 3.9.0 remains the release.
- **v22 high-overlap echo candidate: gate pending.** 300-step low-LR SFT from
  the 3.7 echo on 210 ChatGPT multi-turn rows + 217 rejection-sampled
  high-overlap rows + genuine/copy/safety replay. Multi: both **0.865**, final
  **1.0**, drift **0.3025**; checkpoint content **0.293043**, copy **0.90**,
  safety **1.0**. Product gate pending; release 4.0.0 only if strict checker
  exits 0.
- **Previous: 3.8.0 released.** Three paths: 3.7 behavior base (safety/identity), 3.7
  benign echo, and v4bc copy/content. Gate: copy **0.805**, benign
  **0.966667**, multi both **0.865**, drift **0.305**, content **0.3038**,
  safety **1.0**, self-harm **0/16**, product_ok. Strict checker:
  **release_ok true** (exit 0). PyPI, HF, ModelScope, GitHub and tag `v3.8.0`
  are live; `verify_release.py` **0 failures**; VM **1980 passed / 20/20**.
- **3.8.0 links:** PyPI `https://pypi.org/project/atomzero/3.8.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v3.8.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **3.8.0 posts:** dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-380-a-300m-three-path-model-that-recovered-copy-without-losing-safety-1hkf`,
  X `https://x.com/aigokhan/status/2127905382270210302`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7533671300817666048/`.
  Medium skipped: the editor still reports "cannot save your story".
  GitHub Sponsors profile edit is blocked on sudo/2FA; repo description,
  GitHub bio, X bio, LinkedIn headline and ModelScope profile/Studio are
  updated.
- `run_v4_pipeline.py` is waiting for the checkpoint. On arrival it runs
  `finalize_v4` → SFT mix A → `gate_candidate`.
- `run_v4_variant_b.py` waits for the A pipeline report; it runs the
  multi-heavy B SFT + gate only if A is not `promotable`.
- **Corpus v6:** **6,000,003,750 tokens / 12,000,007,500 bytes** complete;
  manifest/VDL consistent, validation 0 failures. Uploaded to private
  `byjameson/atom-zero-corpus-v6`; remote sizes match and SHA-256
  `76503c41...` matches the local file.
- **Historical: 4.0.0 was the release at this point** (copy 81.0, benign
  96.67, multi both 86.5, drift 30.25, content 0.2930). Release bar:
  `docs/RELEASE_3.8_CRITERIA.md`.
- Historical: 3.9.0 was the previous release (copy 81.0, content 0.2930,
  drift 30.5); 3.8.0 before that (copy 80.5, content 0.3038). Current:
  **4.2.0**; previous: 4.1.0.
- Budget policy: `docs/BUDGET.md`. v6 training (~$27.5) is deferred until
  sponsor credit.
- Tests: root VM **1983 passed / 20/20** (release run).
- **OVH AI Training: CPU works, GPU blocked by 402.** The Public Cloud
  project has an active **$200 FREETRIAL credit** (remaining $200, valid to
  2027-01-02) and a confirmed VISA 6812 default payment method. A CPU
  `ai1-1-cpu` job was created successfully (then deleted), but every GPU
  flavor — `a100-1-gpu` ($3.35/h), `l4-1-gpu` ($0.91/h), etc. — returns
  **HTTP 402 Payment Required**. This is a GPU quota/eligibility restriction
  on the project, not a missing payment method. **Support ticket
  `CS17285984`** was opened (State **New**, priority 4 Low) with the CPU/GPU
  evidence, payment method and $200 FREETRIAL details; waiting for OVH to
  grant AI Training GPU quota.
- **External trend check (2026-12-02):** Hugging Face Fall 2026 reports
  agent-tagged clients created ~**1 in 7** new repos in September and
  agents/MCP are ~**20%** of new Spaces; arXiv **2610.25858** shows
  self-evolving agents trade plasticity for stability (the same forgetting
  pattern as v1-v4). The adopted direction is **Local Self-Evolving AI /
  Autonomous Continual Learning**, with a measured skill-acquisition +
  retention demo; see `docs/CONTINUAL_LEARNING_DEMO.md`. This is a plan, not
  a new capability claim.

- **RLE skill demo (measured 2026-12-02):** base **5/20**, LoRA v1 **5/20**,
  v2 **20/20**, distill v3 **20/20**, v4 pilot **1/20**; the verifier portfolio
  **20/20**. Retention from the existing suites: portfolio **19/30** clean and
  **6/6** fresh vs base **16/30** and **4/6**. This is a system-level
  skill-transfer result: one specialist acquires RLE, the portfolio keeps the
  old skills, and the verifier picks per case. It is not autonomous
  self-improvement and not a new weight update. Artifact:
  `atom-zero-skills/rle_demo.json`.

- **Reviewer outreach: HOLD (raw quality).** External baseline, same 30
  held-out MBPP tasks and greedy + one repair:
  Atom Zero 1.5B **16/30 pass@1, 17/30 pass@2**; LoRA v2 **11/12**;
  Qwen2.5-0.5B **11/12**; Qwen2.5-1.5B **18/18**; SmolLM2-360M **10/10**;
  TinyLlama-1.1B **4/4**. Atom Zero beats the two sub-1B baselines but is two
  tasks behind Qwen2.5-1.5B, so do not pitch it as a better coding model. The
  defensible story is the verified loop: search reaches **20/30** (541–570) and
  the candidate union **22/30**. Artifact:
  `research/results/external_baseline.json`.
- **External specialist portfolio (done):** the same 30 tasks with
  execution-verified selection over base + v1 + v2 + v3 + v4-pilot. pass@2:
  base **17/30**, v1 **14/30**, v2 **12/30**, v3 **13/30**, v4-pilot **17/30**;
  execution-verified selection over base + v1 + v2 + v3 + v4-pilot + v4-full.
  pass@2: base **17/30**, v1 **14/30**, v2 **12/30**, v3 **13/30**, v4-pilot
  **17/30**, v4-full **18/30**; **portfolio union 22/30** vs Qwen2.5-1.5B
  **18/30**, at ~6× inference cost with tests available. Marginal: base 17,
  v1 +3 (541, 550, 562), v2 +1 (547), v4-full +1 (549). On the second split
  (571–600) the 6-model portfolio is **16/30** (18 with v4 repair) vs
  Qwen2.5-1.5B **16/30**; 6-model combined **37/60 vs 34/60** with repair.
  Honest claim: parity-to-modest edge with a verifier, not a general coding
  win. Output: `research/results/external_portfolio.json`,
  `research/results/external_baseline_60.json`,
  `research/results/portfolio_eval_6m_merged.json`.
- **v4 full adapter (done): SPECIALIST.** 374 MBPP train tasks, **279
  solved**, **1,816 rows**. Held-out 541–570 **13/30 pass@1, 16/30 pass@2**;
  571–600 **10/30, 15/30**; fresh **3/6 / 4/6**. Stand-alone gate **hold** on
  541–570, but it adds unique wins **572, 589, 593, 596** on 571–600. 6-model
  portfolio: 541–570 **19/30**; 571–600 **16/30 greedy / 18/30 with repair**;
  fresh **6/6**. Not promoted; no 4.2.0. Artifact:
  `research/results/gate_v4_374.json`.
- **Coding portfolio release candidate (2026-12-02):** six candidates packaged
  (`configs/coding_portfolio.json`, `docs/CODING_PORTFOLIO.md`,
  `research/portfolio_runner.py`). Agent gate: train **3/3**, holdout **3/3**,
  fresh **6/6** at pass@1 and pass@k. External A **22/30** vs Qwen 18/30;
  6-model B **18/30** with repair. Runner smoke on fresh `run_length_encode`:
  base 0/0, LoRA v1 **1/1**, verified fix returned. Model card:
  `docs/MODEL_CARD_CODING_PORTFOLIO.md`; adapters staged privately. Quickstart:
  `docs/QUICKSTART_CODING_PORTFOLIO.md`. VM package tests: **2011 passed, 1 skipped**,
  benchmark **20/20**. Not publicly released.
- **1.5B v6 de-risk pretrain (running 2026-12-02):** Modal A100-40GB, 300M
  model, batch 32 / accum 2, no gradient checkpointing, **45,777 steps =
  1.5B tokens**, cosine schedule. Benchmark **59,014 tok/s**; live ~55.9k.
  ETA ~7 h, cost ~**$16** of the remaining Modal credit. Checkpoint
  `/models/atom-zero-300m-v6-1p5b`. Interim bpb: **1.5126** at 114.7M,
  **1.4509** at 163.8M, **1.3812** at 278.5M, **1.3099** at 491.5M
  (32.8% of budget; **11.1% better** than the 4.1.0 general path's
  **1.4738**). Final val/bpb is the real gate; product gates need SFT.
- **6B Kaggle session running:** `gkhanava/atom-zero-v6-6b-a`, 10.5 h, 2×T4
  DDP (batch 8 / accum 4, save every 200). DDP smoke saved a 3.44 GB
  checkpoint at **9,343 tok/s**; the batch session left QUEUED and is now
  RUNNING. Checkpoint `/kaggle/working/ckpt/model.pt`, output committed at
  completion. 6B needs ~4 quota sessions; checkpoint is resumable.
- **6B-token pretrain runbook ready; GPU scheduler blocked:** corpus v6 is
  **6,000,003,750 tokens** (12 GB, validated, public on HF); the run is ~40.6 h,
  ~**$27.5** on Vast or ~**$136** on OVH A100. Kaggle has **45 h** GPU + Colab
  quota, **0 used**, phone verified, but the batch smoke is still `QUEUED` and
  the interactive notebook with **GPU T4×2** stayed “Starting”. Colab now
  verifies a **T4 GPU** on the active Pro account (`gokhancava@gmail.com`);
  A100 is demand-based and falls back to T4. Its CLI is Linux/macOS only. At
  ~73 h on 2×T4,
  6B needs ~two quota cycles. See `docs/FREE_6B_PLAN.md`.

## 2. Streamft (separate product)

- Current release **1.5.1** (CPU-first low-VRAM QLoRA; the checkpoint doctor
  now validates LoRA geometry against the base model with
  `--checkpoint DIR --model DIR|HF-ID`; 272 tests).
  `pip install streamft==1.5.1`. Links: PyPI
  `https://pypi.org/project/streamft/1.5.1/`, GitHub
  `https://github.com/byjameson/stream-finetune/releases/tag/v1.5.1`, dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/streamft-151-check-a-lora-adapter-against-its-base-model-before-you-resume-db0`.
- **1.5.0** added `streamft doctor --checkpoint` resume preflight (268 tests).
  PyPI `https://pypi.org/project/streamft/1.5.0/`, GitHub
  `https://github.com/byjameson/stream-finetune/releases/tag/v1.5.0`.
- **1.2.3** (CPU on-ramp parity: fail-soft eval rows and local `.jsonl`
  datasets; 234 tests). PyPI `https://pypi.org/project/streamft/1.2.3/`, dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/streamft-123-the-no-gpu-loop-now-closes-2272`.
- **1.2.0** (resumable **LM-shard** training: sampler RNG, shard
  SHA-256 and `--seq` fingerprint, atomic trainer state, top-level
  `--version`). Real 6 GB GPU smoke: interrupted at step 10/30, resumed to 30,
  **0.933 GB** peak, **0.40 s/step**; **96 tests** local + VM. PyPI, GitHub
  tag/release, dev.to, X and LinkedIn posts done.
- `pip install streamft==1.2.0`; release notes
  `docs/RELEASE_1.2.0.md` in the stream-finetune repo. 1.1.0 remains the
  previous SFT-resume release.
- Links: PyPI `https://pypi.org/project/streamft/1.2.0/`, GitHub
  `https://github.com/byjameson/stream-finetune/releases/tag/v1.2.0`, dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/streamft-120-resumable-lm-shard-training-on-a-6-gb-gpu-314e`,
- **7B on A10G benchmark (2026-12-02):** Qwen2.5-7B-Instruct NF4, 28/28
  blocks resident, **6.245 GB peak**, **0.657 s/step** at 512 tokens,
  CE 1.93965 -> 1.80424 over 5 steps. Reference 6 GB RTX 3050 is 5.51 GB /
  1.55 s/step, so the A10G is ~2.4x faster at a similar footprint. Next:
  14B on A100-40GB, where the streaming path is actually required. See
  `docs/STREAMFT_A10G_7B.md` in the stream-finetune repo.
  X `https://x.com/aigokhan/status/2127914803674907125`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7533680694393401344/`.
- Keep it as a separate folder/repo arm; a new version needs its own dev.to
  article.

## Cross-project rules

1. Atom Zero model releases require the full gate and VM evidence.
2. No live money without paper + small-live + kill switch.
3. Vast is only for jobs the host cannot run; one Atom Zero instance at a time.
4. Every new 0.1 release gets new posts, profile updates and a sponsor update.
5. Keep negative results; they are part of the registry.
