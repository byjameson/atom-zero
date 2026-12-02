# Project dashboard

Date: 2026-12-02 09:30 local

Two active arms: **Atom Zero** and **Streamft**. Web3 is a paused research
archive; Binance quant is frozen. They share the rule: **no live money without a
gate**, and no new Vast spend on the Atom Zero line until the current
credit/result is clear.

## 1. Atom Zero (main model)

- **4.1.0 released and verified.** Best-of-2 decoding + hard-zero echo. Routed
  gate: copy **0.810**, key **0.845**, content **0.293043**, benign
  **0.966667**, safety **40/40**, self-harm **0/16**, multi drift **0.2275**,
  final **1.0**, both **0.93**, turn **0.965**. Checkpoint **promotable**,
  product_ok, strict checker **release_ok true** (exit 0). PyPI/HF/ModelScope/
  GitHub/tag `v4.1.0` live; `verify_release.py` **0 failures**; VM **1993 /
  20/20**.
- **4.1.0 links:** PyPI `https://pypi.org/project/atomzero/4.1.0/`, GitHub
  `https://github.com/byjameson/atom-zero/releases/tag/v4.1.0`, HF
  `https://huggingface.co/byjameson/atom-zero-300m`, ModelScope
  `https://modelscope.cn/models/byjameson/atom-zero-300m`.
- **4.1.0 posts:** dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-410-best-of-2-decoding-cuts-multi-turn-drift-ol8`,
  X `https://x.com/aigokhan/status/2128052031315476858`, LinkedIn recent
  activity. GitHub/profile/X/LinkedIn/ModelScope bios and Studio title are
  4.1.0; GitHub Sponsors edit is blocked by sudo/2FA.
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
- **Sponsor appeal (urgent).** Vast credit ~**$4.80**, no instance running.
  Posts: dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-needs-gpu-sponsors-to-keep-shipping-honest-small-models-4m3l`,
  X `https://x.com/aigokhan/status/2128020278554828934`, LinkedIn recent
  activity, GitHub issue `https://github.com/byjameson/atom-zero/issues/1`.
  Sponsors goal text now says the credit is nearly exhausted. ModelScope
  profile fixed to 4.0.0 through the users/info API.
- **Launch/demo milestone.** README now leads with "ask your documents, on
  your own machine", a `pip install` + `atomzero-quickstart` block and a real
  cited-answer screenshot (`docs/assets/atomzero-demo-63m.jpeg`). Local demo
  verified at `127.0.0.1:8013`: "What is the launch code?" -> L-7781 with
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
  Colab Pro is logged in but could not assign a T4 backend at this moment;
  retry later. Modal is the primary GPU path.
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
- GitHub Sponsors profile and $10k goal updated to 4.0.0. Storage Box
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
- **4.0.0 is the released model** (copy 81.0, benign 96.67, multi both 86.5,
  drift 30.25, content 0.2930). Release bar:
  `docs/RELEASE_3.8_CRITERIA.md`.
- 3.9.0 remains the previous release (copy 81.0, content 0.2930, drift 30.5);
  3.8.0 before that (copy 80.5, content 0.3038).
- Budget policy: `docs/BUDGET.md`. v6 training (~$27.5) is deferred until
  sponsor credit.
- Tests: root VM **1983 passed / 20/20** (release run).

## 2. Streamft (separate product)

- Released **1.2.0** (resumable **LM-shard** training: sampler RNG, shard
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
  X `https://x.com/aigokhan/status/2127914803674907125`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7533680694393401344/`.
- Keep it as a separate folder/repo arm; a new version needs its own dev.to
  article.

## 3. Web3 (PAUSED) / Binance quant (FROZEN)

### Binance quant — FROZEN

- Stopped by user request on 2026-12-01; focus moved to Atom Zero and Streamft.
- `quant/` keeps the negative-results archive: **36 tests passed**, every
  walk-forward (5m/15m/1h, BTC/ETH) failed; funding carry is thin/negative after
  realistic fees. Evidence: `quant/results/SUMMARY.md`.
- Do not add new Binance strategies unless the user explicitly reopens it.

### Web3 — PAUSED

- **Paused by user request on 2026-12-01.** No collectors, monitors or price
  loops are running. The code and negative results are kept as a research
  archive; do not add new web3 strategies unless the user reopens it.
- `web3/` has Uniswap v2/v3 quotes, cross-DEX v2 arbitrage scanner, gas model,
  token allowlist, BSC PancakeSwap/BiSwap/MDEX/ApeSwap/BakerySwap connectors, a
  Solana Jupiter quote, GoPlus security, a paper gate and a trailing-stop
  backtest.
- **87 tests passed** locally and on the VM.
- Research loop: trending + new-pool sources, GoPlus security, non-overlapping
  walk-forward, candidate registry, forward paper book. New-pool scan found 2
  screened candidates and rejected both (few_holders). Entry-mode branch:
  momentum/mean-reversion produce big initial FIGHT returns (+25.5%/+27.1%) but
  non-overlap medians are -0.005%/-0.055%; the momentum mean (+2.13%) is driven
  by one +29.3% window. No robust edge, no paper candidate.
- Sub-minute collector: BSC V2, PancakeSwap V3 and Infinity CL Swap logs,
  10s bars. Live: WBNB/USDT 211 swaps -> 46 bars; ARK/USDT 355 -> 46; ONE/WBNB
  2,110 swaps in ~150s -> 16; FIGHT Infinity/IDOL V3 46 bars. 10s forward
  loop: 4 pools (FIGHT/RIVER Infinity, IDOL V3, WBNB/USDT V2), 1,000-block
  backfill FIGHT 904 / RIVER 545 / WBNB-USDT 191 swaps, 0 errors, 46 bars
  each, validation every 5 min with a 90-bar window. First full 10s validation:
  all 4 rejected (WBNB -1.07%, RIVER -0.20%, FIGHT -0.97%, IDOL -0.19% median;
  3 windows each; 0 paper). Adaptive out-of-sample (train 60, test 30): FIGHT
  1/6 positive, median -0.025; RIVER 1/6, -0.169; IDOL 1/5, -0.007; WBNB 0/6,
  -0.164; all failed. Cross-venue RIVER (Infinity 0.007% vs Pancake V3 0.25%):
  44 common 10s bars, mean 0.73 bps, median 1.01 bps, max 43.1 bps; 50 bps
  costs -> net -23.31 bps at the best print; not passed. Short 10s samples are
  negative after costs, so longer forward collection is required.
- Live BSC scan and a live Solana Jupiter quote verified; continuous BSC
  read-only monitor is running and logging snapshots. 3-venue first 76
  snapshots: **0 profitable**, best net -$0.3209, 0 RPC errors.
- Live token safety via GoPlus: WBNB no honeypot, 0% tax, 9M holders, no flags.
- Live triangular scans: single-DEX best -$0.447; multi-venue best -$0.466; no
  cycle after gas. Router `getAmountsOut` matched pool math (1 WBNB -> 559.415
  USDT). Five-venue cross-DEX scan best -$0.334 at 0.1 WBNB.
- Trending trailing scan (last 30%, 50 bps fees): RIVER safe **+12.48%**
  (2 trades), FIGHT safe **+26.97%** (3 trades), ARIA safe **-0.27%**; JCT/COAI
  proxy, EVAA/LIGHT/BASED/PIEVERSE mintable -> rejected. Multi-split validation:
  RIVER **4/4 positive**, 9 trades, median +11.92%, worst DD 2.17%; FIGHT
  **4/4 positive**, 13 trades, median +26.66%, worst DD 1.84%. Daily timeframe
  fails: RIVER 0 trades, FIGHT 12 trades median -2.46%. Non-overlapping
  250-bar walk-forward also fails: RIVER 1/4 positive, median -1.06%; FIGHT
  2/4 positive, median -0.37%. IDOL initial pass **+2.33%**, 9 trades, PF 1.41,
  but non-overlap fails: 4 positive windows, 24 trades, median -0.86%. AGT
  initial **+2.96%**, 8 trades, but non-overlap fails: 2 positive, 33 trades,
  median -1.24%. With 3-page history: RIVER median -1.01%, FIGHT -0.10%; all
  rejected for live. 5-venue monitor: 110 snapshots, 0 profitable, best
  -$0.3024. Persistent paper book historical replay (AGT/RIVER/FIGHT, 3 pages,
  50 bps): **10k -> 7,533**, 76 trades, negative; forward state initialized at
  10k and flat. No fixed profit cap; exits trailing/hard.
- Live BSC snapshot: WBNB/USDT reserves 13,372 WBNB / 7,502,248 USDT; 1 WBNB
  quote ~559.6 USDT. BSC Pancake/BiSwap/MDEX best arb snapshot
  **-$0.349** at 0.1 WBNB (gas $0.09) -> no arb at that moment.
- Live Solana Jupiter quote: 1 SOL -> ~73.22 USDC.
- **No wallet keys, no signing, no live orders.**
- Next: BSC multi-venue continuous monitoring, then fork/paper simulation;
  Solana Raydium/Orca account adapter only after a real quote-edge test.

## Cross-project rules

1. Atom Zero model releases require the full gate and VM evidence.
2. Quant/web3 never gets live funds without paper + small-live + kill switch.
3. Vast is only for jobs the host cannot run; one Atom Zero instance at a time.
4. Every new 0.1 release gets new posts, profile updates and a sponsor update.
5. Keep negative results; they are part of the registry.
