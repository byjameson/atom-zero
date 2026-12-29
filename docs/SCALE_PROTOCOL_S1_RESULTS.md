# Scale Protocol 63M -> 126M - S1 LR-Dev Screen Results

Date: 2026-12-29 (UTC). Status: **S1 COMPLETE - `SELECT_LR002` (default Muon
lr 0.02; S2 126M phase `s2_126m`)**.

S1 is a short, pre-registered 126M smoke/LR-dev screen on the full corpus-v6
with the confirmed Modern block + Muon recipe. Both arms completed and are
VALID/finite on the frozen non-gate dev metric `dev_tail64_nll`: the default
`lr0.02` arm scored **3.109593253582716** and the `lr0.01` probe scored
**3.146977735683322** (lr0.01 worse by **+0.037384482100605965 nats**,
+1.2022%). Because the frozen rule selects lr0.01 only if
`delta = dev_nll(lr0.01) - dev_nll(lr0.02) <= -0.01 + 1e-12`, and the observed
delta is **+0.037384482100605965** (0.0473844821 nats above that boundary),
S1 selects **default Muon lr 0.02**. The selected S2 126M phase key is
**`s2_126m`**; the pre-frozen `s2_126m_lr001` alternate (and the lr001
alternates for S3/S4) **must NOT be used**. This is an LR-selection protocol
result only: it makes no capability, release, ASI/RSI, Terminal-Bench or
scaling claim, scored no frozen gate slices, and did no frozen-eval tuning.

## 1. Pre-registered protocol (frozen before launch)

- Source branch `research/scale-protocol-126m`; base commit
  `aebfc3f3d56d7ac0f2d0ee670ea3e29d7873409b` (`agent/dev`,
  `docs(storage): record 2026-12-29 archive receipts`); frozen S0 package
  commit `f37e129c648d5688723ae7c1ae7269b08a2c5aff`, followed by launch-blocker
  and handoff fixes `3359ac09cf32c62cb2835a2034458b16a378ea9d` and watcher
  hardening `575a3bef5c160cacbdcf05bb57c98926311ee907`; worktree
  `C:/Users/biris/AppData/Local/Temp/opencode/scale_protocol_wt`. Publishing
  remains local-only.
- Frozen prereg `docs/SCALE_PROTOCOL_PREREG.md`: 53,117 B, LF-only raw SHA-256
  **`e2cfd50e46ad83a0b808e8f7c7b87907dbda83ba6c4c2a13381a4d27b2fe10a4`**.
- Frozen configs (all LF-only; raw = LF SHA-256, confirmed on branch and in
  pods):

  | File | LF/raw SHA-256 | Canonical JSON SHA-256 |
  | --- | --- | --- |
  | `research/scale_protocol_s1_lr002_config.json` | `a4607fa347701a91f477173ad23f6bae69dd9536efe6554e12fcb5f313321f42` | `31f5080d1d33ff1d6fef79d5281ac44cc42041c3299d6402eee91dd850b4e193` |
  | `research/scale_protocol_s1_lr001_config.json` | `2d29c9b6bd5cf17da537fddd550b4b87df9a34fa7b30596c5c504d82ff678c2f` | `65a6c01e4a04df06bed67252e330ccb900d3678a07f98712ae4dc277e4bad0f8` |
  | `research/scale_protocol_config.json` (umbrella) | `d6be3fc2201b4eca0e600189cf9798e5ab77ed94296c1a30de9e7592606dc061` | `263f0d90bde269c1d6fa0a799d1353f98beb761b340dad977b6d85b3d95e266e` |

  Other frozen pins: eval manifest raw SHA-256
  `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`;
  copied JEPA fresh-slices manifest raw SHA-256
  `54e9f4b06161969b32c038591fc7e0ae6e43d743258e8624a7c52143ec60b963`;
  source manifest canonical SHA-256
  `a29f01397ef7c73dfcc7ded798338e375a737f5144798ae481ef4da9a79a334d`;
  seed-scan receipt SHA-256
  `7d50931aef8c854f648fcc63e0a0c63040f6e52902ccaef6ecc91c8093efe4b6`;
  tokenizer `data/chat_en_bpe8k.json` SHA-256
  `158f9fc22d37f895f98042cd721dd7bd83a35fbe9f17f426da28569be1ff2339`
  (551,291 B, vocab 8192); all 8 frozen eval slice `.bin` files verified
  (65,664 B each) with pinned SHA-256s in the eval manifest.
- Frozen bundle `%TEMP%/opencode/scale_protocol_bundle.tar`: **556,777 B**,
  SHA-256
  **`13b3766342db6407fcd16a6de42b0ee22d0af2718d5cc64756393a2f8a29da55`**,
  67 tar members (66 pinned files + `pins.json`); `pins.json` SHA-256
  `77ff0255be5cfcb36a3d826f18281de41fc0bc9a4d19ee1b5e24d55d7b45fbc5`
  (66 pins); no corpus included in the bundle. The pod launch log verified
  local = remote bundle SHA-256.
- Model (126M scale candidate, identical on both arms): 12 layers, dim 896,
  14 heads (head_dim 64, RoPE even), SwiGLU ff 2496, vocab 8192, max_seq 512,
  causal SDPA, Modern block preset (RoPE + RMSNorm + SwiGLU + QK-norm + value
  residual + gated attention); no TTT, no speedrun tricks, no GDN/hybrid, no
  logit softcap, no bigram hash. Exact CPU/preflight parameter count
  **126,603,827** (config dict exact; from_config round-trip exact;
  ratio 2.008722x vs 63M control 63,027,047).
- Frozen recipe (only Muon lr differs between arms): Muon optimizer
  (`momentum 0.95`, Nesterov on, NS steps 5, wd 0.1, scale standard) with
  `--muon-lr 0.02` on `s1_lr002` and `--muon-lr 0.01` on `s1_lr001`;
  AdamW fallback lr 6e-4, betas (0.9, 0.95), wd 0.1, eps 1e-8; cosine
  schedule warmup 16 to 0.1x base lr over 763 steps; grad clip 1.0; fp16
  autocast + GradScaler; `--no-checkpoint` (no per-block gradient
  checkpointing); batch 32 x grad_accum 8 x seq 512 = 131,072 tokens/step;
  **763 steps x 131,072 = 100,007,936 tokens per arm**; log-every 10,
  save-every 500. Pre-registered primary path
  `batch32xaccum8_nocheckpoint` (fallback `batch16xaccum16_nocheckpoint` was
  not triggered).
- Data and sampler: pinned full corpus-v6 (`tokens.bin`), exact size
  **12,000,007,500 B**, **6,000,003,750 uint16 tokens**, SHA-256
  **`76503c41d1481f5419a36ad4f1fbc4d6c9bd8f01f2a592bd61750b2a55bb7b0e`**.
  All 8 frozen eval slice ranges are excluded from training before the seeded
  epoch permutation: 11,695,913 total chunks = 11,695,849 base train + 64 val;
  519 excluded chunks (7 slices x 65 + E0 x 64) -> **11,695,330 train chunks**
  and 64 val chunks; 381 trailing tokens (< one 513-token chunk) unsampled.
  Both arms' sampler reports are byte-identical (`85b9bba5...`).
- Frozen S1 dev metric (explicitly non-gate): `dev_tail64_nll` = token-mean
  cross-entropy over the last 64 non-overlapping 513-token chunks of
  corpus-v6 (chunk indices `11695849..11695912`, token range
  `[5,999,970,537, 6,000,003,369)`, 32,768 target tokens, 104,425 decoded
  bytes, same `evaluate_bpb` x/y protocol as `research/eval_pretrain.py`).
  Frozen eval slices were **not scored** in S1
  (`frozen_eval_slices_scored=false`; `mode=dev_tail64_only_non_gate`);
  `no_tuning_on_frozen_eval=true`; no tuning on frozen eval.
- Frozen S1 decision rule (`schema.s1_select_lr`): let
  `delta = dev_nll(lr0.01) - dev_nll(lr0.02)`; select **lr0.01** iff both
  arms are VALID, finite, and `delta <= -0.01 + 1e-12` nats; otherwise select
  default **lr0.02**. If lr0.01 is missing/invalid/non-finite, select default
  lr0.02 (S1 still VALID if lr0.02 VALID); if lr0.02 is invalid/non-finite,
  S1 is NO-DATA and S2 is blocked. Order on one pod: `s1_lr002` then
  `s1_lr001`, seed **20270317** for both (fresh allocation block
  20270317-20270331; fail-closed seed scan zero external collisions). S2 126M
  must use `s2_126m` (lr0.02) after lr0.02 selection; `s2_126m_lr001` must
  not be used. S3/S4 matching selected variants are `s3_126m`/`s4_126m`.

## 2. Execution provenance

- Lium RTX 4090 pod **`atomzero-scale126m-s1`**, huid `swift-shark-dc`, id
  `8a5b1b0c-10c3-4f20-b1ed-26b28b780de8`, ip `105.30.48.146`, port 20010,
  price **$0.25/h**, workspace `/workspace/scale126m`; created
  `2026-12-29T21:07:37Z`, removal scheduled `2026-12-30T01:07:37Z` (4 h TTL).
  `lium_up_s1.json` (2,027 B, UTF-8 BOM, SHA-256
  `468dd54724c7728a552ba02d0da04518a8fd12bbb37c9511ec3a2051ed0ecb42`)
  records `spend_cap_usd=1.0`, below the frozen $1.50 planning ceiling; this
  lower safety cap is not a gate input (see Warnings). Actual elapsed
  run interval ~1.09 h at $0.25/h corresponds to ~$0.27. The pod was removed
  and its absence verified; no GPU pod or watcher was touched by this
  finalization.
- Launch log `run_scale_protocol_s1_launch.log` (UTF-16LE, 6,966 B, SHA-256
  `f503d61789c6aba2e118e012260c6381705d4cd91bcc91dcaf55c37cd074ce65`):
  `UP_EXIT=0`, exact pod identity above, `SSH_READY attempt=1`,
  `SCP attempt=1 rc=0`, bundle SHA-256 local = remote
  `13b3766342db6407fcd16a6de42b0ee22d0af2718d5cc64756393a2f8a29da55`,
  `EXTRACT_OK attempt=1`, tokenizers 0.23.3 installed, `START rc=0`,
  `STARTED_PID 1185 PHASE_KEY s1 WORKSPACE /workspace/scale126m`. Pod-side
  `check_env` JSON: `ok=true`, errors `[]`, warnings `[]`, pins 66/66
  (`pins_sha256=77ff0255...`), `cuda_available=true`, GPU
  `NVIDIA GeForce RTX 4090` (24,080.9 MiB), Python 3.12.3, torch
  2.12.0+cu130, numpy 2.5.4, tokenizers 0.23.3, free disk 176.22 GB.
- Runner started `2026-12-29T21:09:09Z` (`phase_keys=['s1_lr002',
  's1_lr001']`, workspace `/workspace/scale126m`). Corpus download progressed
  to 11,861,491,712 B and verified at `21:30:47Z`: exact size 12,000,007,500
  B, SHA-256 `76503c41...b7b0e`, tokens 6,000,003,750, token id range
  `[0, 8191]` (min_id 0, max_id 8191), elapsed_s 25.2 for final verification
  pass. Both arms ran on the first attempt, primary batch path only, no
  fallback trigger, no retries/resumes:
  - `s1_lr002` (Muon lr 0.02): trainer start `21:30:48Z`, exit rc=0 at
    `21:52:30Z` (trainer elapsed 1301.7 s, peak GPU 14,351.0 MiB); eval start
    `21:52:32Z`, eval ok `21:52:44Z`; `run.json`/`eval.json` created
    `21:52:44Z`.
  - `s1_lr001` (Muon lr 0.01): trainer start `21:52:44Z`, exit rc=0 at
    `22:14:07Z` (trainer elapsed 1282.8 s, peak GPU 14,351.0 MiB); eval start
    `22:14:09Z`, eval ok `22:14:35Z`; `run.json` created `22:14:35Z`
    (`eval.json` created `22:14:34Z`).
  - Final `status_s1.json`: `state=complete`, `stage=complete`, step 763,
    total_steps 763, `completed_runs=2`, `arms_failed=[]`, `corpus_verified=
    true`, `elapsed_s=1279.7`, `updated_utc=2026-12-29T22:14:35Z`. Combined
    summary `artifacts/s1/summary.json` created `2026-12-29T22:14:35Z`,
    status `VALID`, `failures={}`, both arms VALID. Final checkpoints were
    saved (1,159,346,640 B each) with metadata SHA-256 recorded below;
    checkpoint weight files were excluded from download/archive by frozen
    watcher policy and removed with the pod; only metadata is retained.
- Watcher start `2026-12-29T21:09:57Z`; identity verified; polls observed
  `downloading` -> `training` and runner complete at `22:15:09Z`. The results
  tar `s1_results.tar.gz` (14,151 B, SHA-256
  `9ad49d8257129c98afd89e4dc405933b29f0cbb1f461519ae4a398b8a7640f76`) was
  downloaded at `22:15:20Z`. The initial watcher extraction then failed
  (`unsafe tar member: 'artifacts/s1'`) because the pre-fix `_safe_extract`
  rejected tar directory members, and the failure path crashed while logging
  on cp1254 console stdout (`UnicodeEncodeError`); diagnostics tar
  `s1_diagnostics_failed.tar.gz` (14,013 B, SHA-256
  `465b47d62463595b5ae16854a44783254fd44e471dabfa72fca1070cbf9144d3`)
  was retained. Commit `575a3bef` hardens `_safe_extract` to allow directory
  members (still rejecting traversal/backslash/absolute/device members) and
  makes console logging encoding-safe. During finalization the tar was
  verified to contain 21 regular files (101,200 B) plus 3 directory entries;
  the local `archive/` tree contains exactly those 21 files, 101,200 B, with
  every path/byte/SHA-256 matching the tar (0 missing, 0 extra, 0 hash
  mismatches). Recovery runs at `22:25:16Z`/`22:25:32Z` verified pod absence
  (`pod_removed_verified=true`, `lium_ps_absent=true`) and ran the local
  aggregate (`aggregate_s1.json`, 809 B, SHA-256
  `9c1ea7f6e9a7aa31e7b91ea77b3cc9b081d9888867a805507134a1567a676cfc`,
  `problems=[]`, status `SELECT_LR002`). See Warnings for the recovery
  receipt's partial fields.
- Watcher health: row-level check returns no abort on either arm. `s1_lr002`
  had one isolated logged interval dip at step 501 (17,614.6 tok/s; not two
  consecutive intervals after step 10; interval includes the step-500 save);
  all `s1_lr001` rows are >= 43,035.8 tok/s; final logged intervals were
  79,796.6 tok/s (lr002) and 76,995.5 tok/s (lr001). No abort/divergence or
  memory fallback occurred.

## 3. Results and gate math

### 3.1 Per-arm exact metrics

| Arm | Muon lr | `dev_tail64_nll` | ppl | bpb | Train wall (s) | Final logged train loss | Final logged tok/s | Peak GPU MiB | Checkpoint bytes | Checkpoint SHA-256 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `s1_lr002` (default; selected) | 0.02 | **3.109593253582716** | 22.411926575711615 | 1.40774364468664 | 1,301.74 | 2.8228 | 79,796.6 | 14,351.0 | 1,159,346,640 | `878e2a131ef7e137631e0b225f9e742359a045a0dc555f38d5473426efd22c52` |
| `s1_lr001` (probe; not selected) | 0.01 | **3.146977735683322** | 23.26564329514045 | 1.4246679697656177 | 1,282.76 | 2.8583 | 76,995.5 | 14,351.0 | 1,159,346,640 | `dbb325788b23c9fc0f4d71fd4a31e7aa950152ff12c65a79ce5caf7a4d424a05` |

Both arms used the same seed 20270317, 763 steps, 100,007,936 tokens, 64
dev windows / 32,768 target tokens, chunk indices `[11695849, 11695912]`,
token range `[5999970537, 6000003369)`, decoded bytes 104,425, and identical
`windows_sha256` `9d7a3234846a3f0b6a9aec3d1aba3324d46f6dbabcf1bb74e22a55fea7307bd1`.
Both `eval.json` modes are `dev_tail64_only_non_gate` with
`frozen_eval_slices_scored=false`, `all_finite=true`, `problems=[]`.

### 3.2 Frozen decision calculation

- `dev_nll(lr0.01) = 3.146977735683322`
- `dev_nll(lr0.02) = 3.109593253582716`
- `delta = dev_nll(lr0.01) - dev_nll(lr0.02) = +0.037384482100605965` nats
  (+0.016924325078977676 bpb; lr0.01 ppl 23.265643 vs lr0.02 ppl 22.411927,
  ppl ratio 1.038092; +1.2022306% relative to lr0.02 loss).
- Frozen pass condition for lr0.01: `delta <= -0.01 + 1e-12 =
  -0.009999999999` nats. Observed delta is **+0.037384482100605965**, which
  is greater than the boundary by **+0.047384482099605965** nats (the
  condition is false; lr0.01 is worse, not better by >= 0.01 nats).
- Both arms VALID/finite; lr0.02 arm VALID/finite. Therefore:
  - `aggregate_s1.json` (`schema=atomzero.scale_protocol.aggregate.v1`):
    phase `s1`, metric `dev_tail64_nll`, `status=SELECT_LR002`,
    `selected_muon_lr=0.02`, `selected_s2_126m_phase_key=s2_126m`,
    `lr001_valid=true`, `lr001_finite=true`, `lr002_valid=true`,
    `lr002_finite=true`, `problems=[]`, `lr001_problems=[]`,
    `lr002_problems=[]`, `no_tuning_on_frozen_eval=true`,
    `uses_frozen_eval=false`, `claims=none`,
    `rule=select_lr001_iff_both_valid_finite_and_dev_delta_le_minus_threshold`,
    `threshold_nats=0.01`, `boundary_tolerance=1e-12`,
    `reason="dev delta=0.0373844821006 > -0.01 + 1e-12; default lr0.02"`.
  - `artifacts/s1/s1_decision.json` (`schema=atomzero.scale_protocol.s1_decision.v1`,
    954 B, SHA-256
    `3a13f507ed1605a31f72e5b22dd1cb2f6467e888d0efd2b013c7d972b8258318`)
    agrees and also records `selected_s3_126m_phase_key=s3_126m`,
    `selected_s4_126m_phase_key=s4_126m`, `seed=20270317`, and
    `arms={s1_lr001:{valid:true,error:null},s1_lr002:{valid:true,error:null}}`.
    It is identical to `summary.json.decision`.
  - `artifacts/s1/summary.json` (`schema=atomzero.scale_protocol.summary.v1`,
    9,200 B, SHA-256
    `69ad4cf88e800de7dbf13f29b0ee2df5b53178832147f688bf0659248660f722`)
    has top-level `status=VALID`, `failures={}`, both arms VALID, and the
    same decision.
- **Selection consequence:** S2 126M uses pre-frozen **`s2_126m`**
  (Muon lr **0.02**) after the `s2_63m` control. `s2_126m_lr001` and the
  lr001 S3/S4 alternates were pre-frozen for the alternative outcome only
  and must NOT be used. No re-run, lr sweep extension, seed change, or
  threshold change was performed.

## 4. Integrity, parity and independent verification

- Both runs pass the frozen validators: exact schema/harness/phase_key/name,
  seed 20270317, model variant `126m`, params 126603827 (126,603,827) on
  run/eval/
  checkpoint metadata/summary, exact 28-key model config, status VALID,
  finite true, steps_completed 763, tokens_seen 100,007,936, corpus/eval/
  source/config hashes exact, Muon optimizer metadata lr 0.02 / 0.01
  respectively with momentum 0.95, Nesterov true, NS steps 5, wd 0.1, scale
  standard, base adamw lr 0.0006, warmup 16, checkpoint metadata step 763 /
  seen 100,007,936 / bytes 1,159,346,640 / SHA-256 bound to run and eval,
  primary batch path `batch32xaccum8_nocheckpoint`, one attempt rc=0, no
  fallback trigger. Preflight `preflight_s1.json`: `ok=true`, `errors=[]`,
  `warnings=[]`, 66/66 pins, 126M model audit ok (formula/from_config/params),
  eval 8/8 slices verified, seed-scan ok, CPU smoke ok.
- Manifest/archive integrity: local `archive/` tree 21 files / 101,200 B
  equals `s1_results.tar.gz` member set and SHA-256s; tar SHA-256
  `9ad49d8257129c98afd89e4dc405933b29f0cbb1f461519ae4a398b8a7640f76`.
  Results/log JSONs passed strict JSON parsing (duplicate keys and non-finite
  constants rejected).
- Frozen aggregate re-run (CPU-only, from raw archived `run.json`/`eval.json`
  and frozen configs) produced **byte-identical** `aggregate_s1.json`
  (SHA-256 `9c1ea7f6e9a7aa31e7b91ea77b3cc9b081d9888867a805507134a1567a676cfc`),
  including all problems lists empty and status `SELECT_LR002`.
- Independent verification script (in finalize tmp, CPU-only, read-only;
  archived in `result_meta`): all checks passed, zero discrepancies; it
  independently checks branch ancestry/config/umbrella/source/eval-manifest/
  seed/bundle hashes, per-arm schema/params/seed/tokens/sampler/checkpoint
  bindings, train-row health, exact metric values and gate math, aggregate
  rerun parity, decision/summary/aggregate cross-agreement, status/
  preflight/runner/launch/watch logs, tar-vs-archive tree equality, and
  results-doc presence/content.
- Targeted offline tests on CPU (worktree):
  `python -B -m pytest -q -p no:cacheprovider tests/test_scale_protocol.py -k
  "frozen_parameter_counts_and_model_config or
  gate_boundaries_and_s1_decision_rules or watcher_helpers_fail_closed or
  pod_info_bom_shapes_and_pod_info_error_cleanup or
  result_validation_and_aggregate_gates"` -> **5 passed, 11 deselected in
  10.98 s**; `python -m py_compile` over all 8 harness modules + test file ->
  rc=0. The watcher test includes the new `575a3bef` regression for allowing
  tar directory members while rejecting traversal/backslash members and
  cp1254-safe logging. Full test file was not rerun (its multi-minute bundle/
  preflight tests already passed at S0 freeze; no training/eval code changed
  since).

## 5. Warnings, caveats and claim scope

- **Recovery receipt fields (not a data error):** `s1_watch_done.json` /
  `receipts/s1_receipt.json` (2,823 B, SHA-256
  `df4e6d7ce9ceec4eac840498c53fce07284c7e5d46947e61a9c4c1bcd75e11e5`) were
  written by `--recover-local` after the initial extraction/console crash.
  They correctly record `status=complete`, `pod_removed_verified=true`,
  `lium_ps_absent=true`, `aggregate_problems=[]`, exact pod identity, seed
  20270317, config name/SHA, and `aggregate_path`, but have partial fields:
  `aggregate_result=null`/`aggregate_gate=null` (the S1 aggregate schema uses
  `status` and has no `gate` object), `downloaded_files=[]` and zeroed
  `monitor` (`polls=0`, `corpus_verified=false`) because the recovery path
  skips polling/download-manifest rebuild, and `pod_removed_attempted=false`/
  `rm_attempts=[]` while absence was verified via `lium ps` (`lium_ps_diag`
  recorded; target pod absent). The actual aggregate is independently
  re-derived in `aggregate_s1.json` and archived artifacts; no evidence is
  inferred from the null fields.
- **Operational warnings:** actual spend cap `$1.00` vs frozen `$1.50`
  planning ceiling (identity/workspace/bundle/config pins unchanged; lower
  cap not a gate input); initial watcher extraction/console failure and
  recovery as described above; `lium_up_s1.json` is UTF-8 BOM (PowerShell
  launcher output). Final `model.pt` weights (1.16 GB per arm) were excluded
  from local archive by frozen watcher policy; only metadata SHA-256/bytes
  are retained.
- **Limitations:** S1 is a single-seed, 763-step LR-dev probe on 126M with a
  non-gate tail-64 dev metric; it is not a scale gate, not a significance
  test, and does not establish that 126M beats 63M or any capability/
  behavior property. The dev metric has no frozen-slice coverage and is
  noisy; no tuning on frozen eval was done. No capability, release, ASI/RSI
  or Terminal-Bench claim is made. Checkpoints are not available locally for
  downstream resume; S2/S3/S4 train from scratch (S4 resumes the S2 126M
  checkpoint per frozen protocol).

## 6. S2 next step and evidence/archive

- **Next step (S2 chain, not launched/touched by this finalization):**
  1. S2-63m control (`s2_63m`, seed 20270317, 19,317 steps / 2,531,917,824
     tokens) must complete and be VALID before launching S2-126m; if control
     is invalid/NO-DATA, do not launch 126M. (An S2-63m control run/watcher is
     already in progress under the parent's active-run list and was not
     touched by this finalization.)
  2. Launch S2-126m with **`s2_126m`** (Muon lr 0.02), NOT
     `s2_126m_lr001`, after checking the S2-63m control. Paired gate metric
     `fresh_macro_nll` over 6 fresh slices, all 8 slices + E0 co-primary
     reported/verified; PASS iff both runs VALID/finite and
     `126M - 63M <= -0.05 + 1e-12` nats; otherwise NO-GO (do not spend 6B
     continuation). No tuning on frozen eval.
  3. Optional S3/S4 only after S2 PASS (if S3 executed, S3 must also PASS for
     S4); use the lr002 frozen variants `s3_126m` and `s4_126m`; S4 resumes
     the matched S2 126M step-19317 checkpoint. Any capability/behavior claim
     requires separate frozen SFT/behavior gates after S4.
- **Local evidence retained (not deleted):**
  `%TEMP%/opencode/scale_protocol_watch/s1/` containing
  `aggregate_s1.json` (809 B, SHA-256
  `9c1ea7f6e9a7aa31e7b91ea77b3cc9b081d9888867a805507134a1567a676cfc`),
  `s1_watch_done.json`/`receipts/s1_receipt.json`, `s1_watch.log` (2,891 B,
  SHA-256 `e552897cdfdb89454280b24e8fcc810773e637d9ecbdbde142a9404fb0ba0f4a`),
  watch stdout/stderr logs, launch log, `lium_up_s1.json`,
  `s1_results.tar.gz`, `s1_diagnostics_failed.tar.gz`, and `archive/`
  (21 files, 101,200 B); finalize verification/tests logs under
  `%TEMP%/opencode/scale_protocol_s1_finalize_tmp/`.
- **Result documents and receipt:** this file
  `docs/SCALE_PROTOCOL_S1_RESULTS.md`; frozen prereg
  `docs/SCALE_PROTOCOL_PREREG.md`; machine-readable finalization receipt
  `research/results/scale_protocol_s1_finalization_receipt.json`. All S1
  artifacts and result metadata are archived to the Hetzner Storage Box under
  `/atomzero-archive/2026-12-29/scale_protocol_s1` (`artifacts/` +
  `result_meta/`) using `research/archive_to_storage.py` (no
  `--delete-local`), with recursive remote file-count/byte/directory/SHA-256
  verification; the archive receipt and exact counts are recorded in the
  finalization receipt JSON and `docs/STORAGE_2026-12-29.md`.
