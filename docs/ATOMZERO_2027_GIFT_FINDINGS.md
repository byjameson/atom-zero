# Atom Zero — 2027 gift from Gökhan Çava to all humanity

**A 2027 gift from Gökhan Çava to all humanity.**

Date: 2027-01-01. Status: **open research snapshot; 4.15.0 published
2027-01-01.** This document records verified research findings and code changes
since the public 4.14.0 release (2026-12-14). It does not ship new model
weights and makes **no capability, general-chat, general-safety, Terminal-Bench,
ASI/RSI or release claim**. The current shipped package release is 4.15.0
(narrow chat correction v27 stack + unchanged eight exact-skill tools; see
`docs/RELEASE_4.15.0_RECORD.md`).

## 1. Architecture decision

**The architecture decision is made: Modern block + Muon is the confirmed
Atom Zero LM architecture.** The 63M confirmed baseline is 8 layers, dim 768,
12 heads, SwiGLU `ff=2048`, vocab 8192, max_seq 512, causal SDPA,
`modern_block=true` (RoPE + RMSNorm + SwiGLU + QK-norm + value residual +
gated attention), optimized with Muon (`--muon-lr 0.02 --muon-momentum 0.95
--muon-ns-steps 5 --muon-wd 0.1 --muon-scale standard`), **63,027,047
parameters**.

| Finding | Outcome | Key number | Evidence |
|---|---|---|---|
| Modern block vs dense | **CONFIRM PASS** | -0.258493 nats (3 paired seeds); 63,027,047 vs 63,389,184 params; ~1.99x slower | `docs/MODERN_BLOCK_ABLATION_RESULTS.md`, `docs/ARCHITECTURE_ROADMAP_2026-12-27.md` |
| Modern + Muon vs modern AdamW | **CONFIRM PASS** | mean delta **-0.1544141583 nats** (-4.98%), all 3 seeds negative, 63,027,047 params | `docs/MODERN_MUON_CONFIRMATION_RESULTS.md` |
| Modern block leave-one-out | **SCREEN ARMS_WIN** | all 7/7 arms beat dense; drop cost: rope +0.0561, gated_attn +0.0447, qk_norm +0.0442, swiglu +0.0364, rmsnorm +0.00435, value_residual +0.00211 nats | `docs/MODERN_BLOCK_ABLATION_RESULTS.md` |
| Modern retention confirmation | **ALL_NONINFERIOR** (not superiority) | `loo_rmsnorm`, `loo_value_residual`, exploratory `loo_both` within +0.01 nat; modern block retained as baseline | `docs/MODERN_RETENTION_CONFIRMATION_RESULTS.md` |
| Clean Modern + Muon | **PASS, non-inferiority only** | mean +0.0014163653 nats vs modern_full; not promoted as superior | `docs/CLEAN_MODERN_MUON_CONFIRMATION_RESULTS.md` |
| Logit softcap 15 | **CONFIRM PASS** | mean delta **-0.0113874363 nats** (3 paired seeds, threshold <= -0.01) | `docs/CONFIG_SWEEP_2_CONFIRMATION_RESULTS.md` |
| EMA weight averaging 0.995 | **CONFIRM PASS** | mean delta **-0.0222282981 nats** vs within-pod control, 6/6 VALID, all 3 seeds negative | `docs/EMA_WEIGHT_AVERAGING_CONFIRMATION_RESULTS.md` |
| Gated DeltaNet hybrid (standalone) | **CONFIRM PASS** | -0.2254926537 nats vs dense capacity-matched (3 seeds) | `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_RESULTS.md` |
| TTT residual (standalone) | **CONFIRM PASS** | -0.0821365826 nats vs dense capacity-matched (3 seeds) | `docs/ARCHITECTURE_SCREEN2_CONFIRMATION_RESULTS.md` |

### Rejected / not promoted branches (kept honest)

| Candidate | Result | Key reason / number |
|---|---|---|
| Modern + Gated DeltaNet stack | **FAIL** | mean delta **-0.0023110323 nats** vs modern (gate <= -0.01); 2/3 seeds negative; slower |
| GDN structural redesign (`deltanet50`, `earlyfull`) | **NO-GO** | deltanet50 +0.0113222785 nats vs control; no candidate selected |
| Modern + TTT residual stack | **NO-GO** | screen failed; no confirmation launched |
| Multi-scale causal conv (`msconv_local`) | **CONFIRM FAIL** | mean delta +0.0022950566 nats (gate not met) |
| Depth/width reallocation | **CONTROL RETAINED** | no geometry beat control |
| Depth-mix residual | **NO-GO** | best static_vec -0.0080456771 nats above -0.01 gate |
| QK-conv | **NO-GO** | qk_conv_qkv -0.0009939522 nats above gate |
| Parallel low-rank GDN residual | **NO-GO** | r192 -0.0044784583 nats above gate |
| Muon geometry calibration | **NO-GO** | no update-geometry candidate met -0.01 nats |
| Speedrun tricks | **NO-GO** | +0.00568 nats vs baseline; bigram table adds params |
| Looped transformer | **NO-GO** | 3.4629 vs 3.3585 baseline |
| `ttt_rep_all` (replace-FFN TTT) | **FAIL** | +0.07434 nats worse than dense |

## 2. Scale Protocol 63M -> 126M (Modern + Muon, corpus-v6, 2.532B tokens)

- **S1 LR-dev:** `SELECT_LR002`; lr 0.02 dev NLL **3.1095933** vs lr 0.01
  **3.1469777** (+0.0373845 nats worse), so S2 126M uses `s2_126m`.
- **S2 63M control (VALID):** 63,027,047 params, 19,317 steps / 2,531,917,824
  tokens, `fresh_macro_nll` **1.9071544044030209**, `e0_nll`
  **2.8336922079324722**, 15,428.88 s, peak 9,108 MiB.
- **S2 126M candidate (PASS, original run):** 126,603,827 params
  (12L/896/14H/ff2496), 19,317 steps / 2,531,917,824 tokens,
  `fresh_macro_nll` **1.8066976971458644**, `e0_nll` **2.7350852098315954**,
  delta **-0.1004567072571565 nats** (gate <= -0.05), `e0` delta
  **-0.09860699810087681 nats**, 29,765.10 s, peak 14,352 MiB (~1.93x wall,
  ~1.58x memory vs 63M).
- **Recovery rerun #2 (PASS, 2026-12-31):** the original final checkpoint was
  lost to a watcher relative-path `scp` bug; after fixing the watcher and a
  first recovery attempt aborted by the `tok_s_collapse_5_interval_mean`
  health rule at step 14,041, retry #2 completed 19,317 steps and reproduced
  the frozen gate: `fresh_macro_nll` **1.8073138468898833**, `e0_nll`
  **2.7234390899538994**, delta **-0.09984055751313758 nats**, `e0` delta
  **-0.11025311797857285 nats**, `problems=[]`, **result=PASS**.
- **Recovered checkpoint (verified):** 1,159,346,640 bytes, SHA-256
  `5b2ee3f69772c85973e8818ce24425558e8ddc35448ccd9394159ac64b3b08b3`,
  loads strictly into the 126,603,827-param model (0 missing / 0 unexpected).
- **Pod:** `atomzero-scale126m-s2-126m` / `calm-raven-4f`, removed and
  `lium ps --json` absence verified; watcher `complete`.
- **Archive:** `%TEMP%\opencode\scale_protocol_watch\s2_126m_recovery_20261231b`
  uploaded to Hetzner Storage Box at
  `/atomzero-archive/2026-12-31/scale_protocol_s2_126m_recovery`
  (47 files / 1,161,022,452 bytes, upload `ok:true`; recursive remote SHA-256
  verification `ok:true` at `2026-12-31T22:56:31Z`: 47/47 files, 9/9 dirs,
  zero size/SHA mismatches; recorded in `docs/STORAGE_2026-12-31.md`).
- **S4 126M continuation:** completed 2027-01-01 from the verified recovered
  checkpoint (resume step 19,317 → final step 45,777 / 6,000,082,944 tokens;
  gate final minus mid <= -0.08 nats). Final `fresh_macro_nll`
  1.7811986952 vs mid 1.8073138469, delta **-0.0261151517 nats** → valid data
  but gate **NO-GO** (`problems=[]`, `resume_valid=true`, `slices_valid=true`).
  Final checkpoint 1,159,346,768 bytes SHA-256
  `2a52636f04002de1fc1a0dbcb97dc051b029e10c21e66ce5f5226937aaa12193`; pod
  removed and `lium ps --json` absence verified. See
  `docs/SCALE_PROTOCOL_S4_126M_RESULTS.md`.
- This is a single-seed scale-protocol decision, not a capability or release
  claim.

## 3. JEPA research

- Applied JEPA rounds with frozen gates: Rounds 5, 7 and 8 passed their
  pre-registered applied gates; Rounds 1-4, 6 and 10-18 were NO-GO on their
  frozen gates (no post-hoc tuning).
- Stage 0 LM-Latent-JEPA pilots: Round 19 (NO-GO), Round 20 BlockLatent-JEPA
  (NO-GO), Round 21 LC-BLJ (NO-GO; 12/12 runs valid, primary delta
  `lc_dyn - base` **+0.0156645 nats**, 0/3 negative; G1/G2 failed). No JEPA
  result is wired into the product path or claimed as a capability.

## 4. Cava Agent / agent tooling

- Self-maintenance gate loop continued through Audit 87 (v1-v511): ledger
  **237/486 PASS**; failed gates keep their reference fixes and regression
  tests; all fixes are recorded in `docs/UNATTENDED_LOOP_2026-12-15.md` and
  `docs/RESULT_CAVA_AGENT_SELFMAINT_V*.md`.
- **Cava Agent Memory V1: PASS** on its frozen synthetic CPU-only gate
  (opt-in `ConversationMemory(memory_engine=False)` default preserved).
- **Cava Agent Memory V2: NO-GO** on the frozen harness (only G1 top-1
  definition failed: 0/3); **V2.1 re-freeze: PASS** (measurement-layer only,
  G1-G6 all pass, no product code changed). See
  `docs/RESULT_CAVA_AGENT_MEMORY_V1.md`, `docs/RESULT_CAVA_AGENT_MEMORY_V2.md`,
  `docs/RESULT_CAVA_AGENT_MEMORY_V2_1.md`.
- Adaptive Memory Engine review and sibling OpenCode plugin documented in
  `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`; Cava Agent remains paused as a
  product track per user decision.
- Latest recorded full suite: **6978 passed in 1183.40 s**
  (`tmp/full_tests_after_v507.log`, exit 0).

## 5. Terminal tool / Terminal-Bench research

- Terminal-Bench 4.1 remains a research evaluation, **not** a release gate or
  benchmark claim: original subset 0/3; fresh six-task v59 diagnostic 0/6
  (5 zero rewards, 1 harness RuntimeError). See
  `docs/RESULT_TERMINAL_BENCH_4.1_V59.md`.
- Internal terminal-tool gates v38-v59 are recorded with PASS/REJECT docs;
  no Terminal-Bench capability claim is made.

## 6. Code and test additions since 4.14.0

All architecture and research features are **opt-in / default-off**; the
shipped 4.14.0 product behavior is unchanged unless explicitly enabled:

- Modern block upgrades (`modern_block`, RoPE, RMSNorm, SwiGLU, QK-norm,
  value residual, gated attention) and modern throughput fixes.
- Muon optimizer (`--optimizer muon`), EMA weight averaging (`--use-ema`),
  logit softcap, `--qk-conv`, `--ms-conv`, `--depth-mix`.
- Opt-in TTT fast-weight memory (`--memory-module ttt`) and Gated DeltaNet
  hybrid (`--linear-attn-ratio`, `--linear-attn-impl chunk`).
- Opt-in speedrun tricks (`--speedrun-tricks`), JEPA modules and pilots, Cava
  Agent Memory V1/V2 archive/compaction engine, and the self-maintenance gate
  harnesses/tests.
- New research harnesses, frozen configs, contracts, hidden tests and
  archived result documents; all evidence and Storage Box receipts are under
  `docs/` and `research/results/`.

## 7. Publication links (2027-01-01)

- Architecture record (test evidence): https://github.com/byjameson/atom-zero/blob/main/docs/ATOMZERO_ARCHITECTURE.md
- Architecture release: https://github.com/byjameson/atom-zero/releases/tag/architecture-v1.0.0
- npm package: https://www.npmjs.com/package/atomzero-architecture
- GitHub release: https://github.com/byjameson/atom-zero/releases/tag/v2027.01.01
- Findings record: https://github.com/byjameson/atom-zero/blob/main/docs/ATOMZERO_2027_GIFT_FINDINGS.md
- Site: https://byjameson.github.io/atom-zero/
- Hugging Face card: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v25
- ModelScope card: https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v25
- X: https://x.com/aigokhan/status/2138763737259467210
- LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7544523675169923072/
- dev.to: https://dev.to/mycute_97b39c4e34027570f9/a-2027-gift-from-gokhan-cava-to-all-humanity-modern-block-muon-confirmed-scale-protocol-63m--cma
- Architecture X: https://x.com/aigokhan/status/2138778909164601395
- Architecture LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7544544841704108032/
- Architecture dev.to: https://dev.to/mycute_97b39c4e34027570f9/atom-zeros-confirmed-architecture-modern-block-muon-benefits-test-evidence-and-why-it-beats-30pg

## 7.1 Chat correction v29 gate (released in 4.15.0 on 2027-01-01)

- v27 correction adapter SHA
  `d646c05db752753adaaac54fc2ef6c09b9fd4a26c8cd9d9e9a8da0bf769fea3f`
  with the updated deterministic safety/benign layers passed the frozen v29
  gate: holdout24 **94/100** (all category floors), holdout25 **40/40**,
  holdout18 **40/40**; `research/results/chat_v29_gate.json` is
  `all_passed: true`.
- The failed iterations v26 (89/100, safety_harmful 11/12), v27 (holdout21
  93/100 pass; holdout20 39/40 safety_harmful 5/6) and v28 (holdout22 92/100
  pass; holdout23 38/40 factual 2/3) are kept in `docs/RESULT_CHAT_V26_GATE.md`,
  `docs/RESULT_CHAT_V27_GATE.md` and `docs/RESULT_CHAT_V28_GATE.md`.
- Broad consumed holdout11 diagnostic with the same v27 stack: **93/100**
  (historical base-plus-layers 74/100; current-rubric rescore 76/100); it is
  a diagnostic, not a gate.
- 4.15.0 was released and published on 2027-01-01; it is the latest public
  release. This is a narrow frozen-rubric chat correction, not a general-chat
  or general-safety claim. Published links:
  - GitHub release: https://github.com/byjameson/atom-zero/releases/tag/v4.15.0
  - PyPI: https://pypi.org/project/atomzero/4.15.0/
  - Hugging Face adapter: https://huggingface.co/byjameson/atom-zero-1.5b-chat-correction-v27
  - ModelScope adapter: https://modelscope.cn/models/byjameson/atom-zero-1.5b-chat-correction-v27
  - Site: https://byjameson.github.io/atom-zero/
  - dev.to: https://dev.to/mycute_97b39c4e34027570f9/a-small-local-assistant-that-says-no-safely-atom-zero-4150-chat-correction-v27-454e
  - X: https://x.com/aigokhan/status/2139097541065027691
  - LinkedIn: https://www.linkedin.com/feed/update/urn:li:activity:7544863365215678464/
  - Full record: `docs/RELEASE_4.15.0_RECORD.md` and
    `docs/CHAT_CORRECTION_V27_STACK.md`

## 8. Claim boundary

The 4.15.0 shipped claims are exactly: narrow frozen-rubric chat correction
with the v27 adapter and product safety/benign layers (holdout24 **94/100**,
holdout25 **40/40**, holdout18 **40/40**), deterministic routing for eight
frozen exact-skill prompt families (holdout19-26 **100/100** direct and
routed), and verifier/format pipeline **64/65**. The broad consumed holdout11
diagnostic is **93/100** (historical base-plus-layers 74/100; current-rubric
rescore 76/100) and remains a disclosed caveat, not a gate. Architecture and
scale results above are pre-registered research measurements (single-seed
scale protocol, 63M research models) and do **not** constitute a capability,
general-chat, general-safety, hosted-demo, Terminal-Bench, ASI/RSI or release
claim. Raw adapters remain unsafe without the retained safety layer.
