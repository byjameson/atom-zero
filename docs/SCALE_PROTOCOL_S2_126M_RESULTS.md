# Scale Protocol S2 126M Results (corpus-v6, 2.532B tokens)

Status: **S2 126M VALID / paired scale gate PASS** (original run). **Checkpoint-handoff caveat:** the original final slim checkpoint (`1,159,346,640` bytes, SHA-256 `2cadaca16e81775f111a05813fcd7c704f91b9ac98cd86c3385577b29f40eb06`) was lost after training when the old watcher used a relative `scp` path; see *Checkpoint incident* below. **Recovery rerun #2 completed 2026-12-31T21:00Z:** a new verified slim checkpoint (`1,159,346,640` bytes, SHA-256 `5b2ee3f69772c85973e8818ce24425558e8ddc35448ccd9394159ac64b3b08b3`) was recovered and the paired gate PASS was reproduced (`fresh_macro_nll` delta `-0.09984055751313758` nats, `e0_nll` delta `-0.11025311797857285` nats); see *Recovery rerun* below. Storage Box archive and S4 launch remain pending.

## Protocol

- Round `scale_protocol_126m_v1`, phase `s2`, paired scale gate control `s2_63m` vs candidate `s2_126m`, seed `20270317`, corpus-v6.
- Both arms: 19,317 optimizer steps, 2,531,917,824 tokens, batch path `batch32xaccum8_nocheckpoint` (32x8 accumulation, no intra-run checkpointing), model stack Modern + Muon (`modern_block=true`, `modern_deltanet=false`, `ttt.enabled=false`, `muon_lr=0.02`).
- Control: 63,027,047 params, 8L/768/12H/ff2048. Candidate: 126,603,827 params, 12L/896/14H/ff2496. Capacity/configs frozen in `research/scale_protocol_s2_126m_config.json` (raw LF SHA-256 `708d49d387196512c43d5e40f1fff39a0834c3b24aa05c39011be5cbf6454856`).
- Frozen eval manifest SHA-256 `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`; no tuning on frozen eval.
- Gate: paired primary `fresh_macro_nll` delta <= **-0.05 nats** (tolerance `1e-12`), required co-primary `e0_nll`. No capability, ASI/RSI or release claim; scale-protocol single-seed decision only.

## Results

| Arm | Params | Steps / tokens | Primary `fresh_macro_nll` | Primary BPB | Co-primary `e0_nll` | Co-primary BPB | Elapsed | Peak GPU |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `s2_63m` control | 63,027,047 | 19,317 / 2,531,917,824 | **1.9071544044030209** | 0.7924339488133093 | **2.8336922079324722** | 1.0622184714119178 | 15,428.88 s | 9,108 MiB |
| `s2_126m` candidate | 126,603,827 | 19,317 / 2,531,917,824 | **1.8066976971458644** | 0.7495858879641272 | **2.7350852098315954** | 1.0252553268261997 | 29,765.10 s | 14,352 MiB |
| Delta (candidate-control) | | | **-0.1004567072571565** | -0.0428480608488821 | **-0.09860699810087681** | -0.0369631445857181 | 1.929x | 1.576x |

Gate: `PASS` â€” delta `-0.1004567072571565 <= -0.05 + 1e-12` nats on frozen primary `fresh_macro_nll`; aggregate `result=PASS`, `problems=[]`, `no_tuning_on_frozen_eval=true`. Co-primary `e0_nll` also improves by `-0.09860699810087681` nats.

Fresh per-domain losses (nats):

| Domain | 63M control | 126M candidate | Delta |
|---|---:|---:|---:|
| code | 0.916506468 | 0.855332357 | -0.061174111 |
| fineweb_edu | 2.859467726 | 2.753569521 | -0.105898205 |
| math | 1.084577316 | 0.994859003 | -0.089718313 |
| smoltalk | 1.685332341 | 1.561104558 | -0.124227783 |
| ultrachat | 2.093301300 | 1.973494167 | -0.119807133 |
| wikitext | 2.803741274 | 2.701826576 | -0.101914698 |

Throughput: control `129,838.65` tok/s (`2,531,917,824 / 15,428.88`); candidate `85,063.33` tok/s (`2,531,917,824 / 29,765.10`), about `0.655x` control. The 126M arm is ~1.93x wall time and ~1.58x peak GPU memory for `-0.10046` nats on the frozen scale gate.

## Checkpoint incident (must remain visible)

- Training and frozen evaluation completed at `2026-12-30T16:59:20Z`; `summary.json` status `VALID`, `eval.json` all-finite on all frozen slices, 19,317 steps / 2,531,917,824 tokens, model checkpoint SHA-256 `2cadaca16e81775f111a05813fcd7c704f91b9ac98cd86c3385577b29f40eb06` (`1,159,346,640` bytes).
- The original watcher then failed with `checkpoint_download_verify_failed`: it invoked `scp checkpoints/s2_126m/model.pt` (relative path) instead of the remote absolute `/workspace/scale126m/checkpoints/s2_126m/model.pt`, then removed the pod at `2026-12-30T17:00:30Z`. The final slim checkpoint weights were not retained. All diagnostic JSON/JSONL/log artifacts (11 files) and the frozen eval were retained and are archived here.
- Therefore the **original PASS is a valid metric/eval result**, but the original trained weights are **not available for handoff**. A separate recovery rerun was launched at `2026-12-30T17:39Z` (pod `atomzero-scale126m-s2-126m`, id `1c1acbe7-2c6e-4ef0-94c4-df76b6ee6d1d`, huid `noble-comet-92`) with the fixed watcher (commit `406f289a`). This document does not claim the recovery rerun completed or that a recovered checkpoint exists; verify the recovery pass and checkpoint SHA before S4 handoff. The watcher bugfix (absolute remote paths + preserve pod on post-completion failure; 16 tests passed) is part of the scale-protocol branch.

## Recovery rerun (retry #2, 2026-12-31)

- Recovery rerun #1 (pod `atomzero-scale126m-s2-126m`, huid `noble-comet-92`) was aborted by the watcher health rule `tok_s_collapse_5_interval_mean` at step 14,041 on 2026-12-31T01:04:56Z; pod removal was verified (`pod_removed_verified=true`). The watcher guard was relaxed for thermally throttled long runs in commit `91863db3` (`research/scale_protocol_wt`).
- Retry #2 pod: `atomzero-scale126m-s2-126m` / huid `calm-raven-4f` / id `08de4900-975a-478d-a096-ec220d572886`, launched 2026-12-31T09:16:23Z (`$0.25/h`, cap `$4.00`). Training completed 2026-12-31T20:21:12Z at step 19,317 / 2,531,917,824 tokens; `elapsed_s=30480.77`, `tok_s≈84.2k`, peak GPU 14,356 MiB, status `VALID`.
- Frozen eval reproduced with small non-bit-identical numeric difference: primary `fresh_macro_nll=1.8073138468898833`, BPB `0.7498673817797732`, co-primary `e0_nll=2.7234390899538994`; paired control `1.9071544044030209` → delta **-0.09984055751313758 nats** (`<= -0.05`), e0 delta **-0.11025311797857285 nats**, `problems=[]`, `result=PASS`, `no_tuning_on_frozen_eval=true`.
- Checkpoint recovered and SHA-256 verified: `1,159,346,640` bytes, SHA-256 `5b2ee3f69772c85973e8818ce24425558e8ddc35448ccd9394159ac64b3b08b3` (matches `checkpoint_meta.json`). Local path: `%TEMP%\opencode\scale_protocol_watch\s2_126m_recovery_20261231b\checkpoints\s2_126m\model.pt`.
- Watcher post-completion: the first checkpoint `scp` timed out at 1,800 s (~93.5% complete on a ~0.6 MB/s Lium link). Resumed with `sftp reget`, SHA verified, then watcher restarted with a local-verified-reuse path and checkpoint `scp` timeout raised to 7,200 s (`research/scale_protocol_watch.py`; `tests/test_scale_protocol.py`: 16 passed). Watcher receipt `s2_126m_watch_done.json` status `complete`, `pod_removed_verified=true`, `lium_ps_absent=true`; `lium ps --json` is empty.
- Paired aggregate with the recovered artifact: `aggregate_s2_126m_paired.json` (`result=PASS`, `problems=[]`). The watcher's own aggregate in `s2_126m_watch_done.json` is `NO-DATA` only because its out-dir lacked the control `s2_63m` artifacts (control lives under `%TEMP%\opencode\scale_protocol_watch\s2\archive\artifacts\s2_63m`); the paired aggregate combined both artifact sets and is the authoritative gate result.
- Archive plan: upload `%TEMP%\opencode\scale_protocol_watch\s2_126m_recovery_20261231b` (checkpoint, artifacts, receipts, logs, paired aggregate) to Storage Box under `/atomzero-archive/2026-12-31/scale_protocol_s2_126m_recovery` and record the receipt before any S4 handoff. No archive upload has been performed yet by this note.

## Decision and next step

- Scale gate decision: **PASS** on original frozen evaluation (`fresh_macro_nll` delta `-0.1004567072571565` nats vs `-0.05` threshold) and **reproduced PASS** on recovery rerun #2 (`-0.09984055751313758` nats) with a verified recovered checkpoint. This is the first paired 63Mâ†’126M scale-protocol pass.
- `promote_to` in aggregate: `S3_optional_or_S4_if_conditions`; per prereg budget path, S3 (optional 126M confirmation) was skipped and the next intended phase is S4, now conditional on archiving the recovered checkpoint/receipt to Storage Box and following the frozen S4 prereg/launch procedure.
- Do not treat this result as a capability, ASI/RSI, or release claim; it is a single-seed scale-protocol measurement.

## Evidence and archive

- Original watch failure: `s2_126m_watch_failed.json` (`pod_removed_verified=true`, `reason=checkpoint_download_verify_failed`, states `downloading,training,complete`).
- Aggregate: `aggregate_s2_126m.json` (paired control from S2 63M + candidate S2 126M; gate `PASS`, parity rerun recorded separately).
- Verification: `scale_protocol_s2_126m_verification.json` (47/47 checks passed, 0 failed).
- Archive root: `/atomzero-archive/2026-12-30/scale_protocol_s2_126m` (artifacts + result_meta). Local evidence retained under `%TEMP%\opencode\scale_s2_126m_finalize\` and `%TEMP%\opencode\scale_protocol_watch\s2_126m\`; no local deletion.
