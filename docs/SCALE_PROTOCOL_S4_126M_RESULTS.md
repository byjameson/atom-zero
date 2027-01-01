# Scale Protocol S4 126M Continuation Results (corpus-v6, 6.0B tokens)

Status: **S4 126M continuation complete — VALID data, gate NO-GO** (delta
`-0.026115151665483838` nats vs gate `<= -0.08`). This is a single-seed
pre-registered scale-protocol continuation result; not a capability,
general-chat, general-safety, Terminal-Bench, ASI/RSI or release claim.

## Protocol and execution

- Round `scale_protocol_126m_v1`, phase `s4_126m`, seed label `20270319`;
  resumed the verified S2 126M recovery checkpoint (`step=19317`,
  `seen=2,531,917,824`, SHA-256
  `5b2ee3f69772c85973e8818ce24425558e8ddc35448ccd9394159ac64b3b08b3`).
- Model: 126,603,827 params (12L/896/14H/ff2496), Modern block + Muon,
  batch path `batch32xaccum8_nocheckpoint`; continuation 26,460 steps to
  total **45,777 steps / 6,000,082,944 tokens**.
- Pod: `atomzero-scale126m-s4-126m` / `zesty-comet-84` (id
  `0ab8c665-1558-44c1-b634-9db55877deb3`, RTX 4090, $0.25/h, cap $4.50).
  Training completed 2027-01-01T10:08:49Z; pod removed and `lium ps --json`
  absence verified at 2027-01-01T10:12:58Z (spend ~$3.25/$4.50, uptime 13.0h).
- Frozen eval manifest `70f6cc99860d11aeeb28ac08a46979f8c196a466dad77f8b7dc5025c56d860b6`;
  no tuning on frozen eval.

## Results

| Metric | Mid S2 126M (step 19,317) | Final S4 126M (step 45,777) | Delta |
|---|---:|---:|---:|
| `fresh_macro_nll` (primary) | 1.8073138468898833 | **1.7811986952243994** | **-0.026115151665483838** |
| Primary BPB | 0.7498673817797732 | 0.7389677482315747 | -0.0108996335481985 |
| `e0_nll` (co-primary) | 2.7234390899538994 | 2.7019174341112375 | -0.0215216558426619 |
| `e0` BPB | 1.0208897420178933 | 1.0128222813715144 | -0.0080674606463789 |

- Gate: `s4_continuation`, `max_delta_nats=-0.08`; observed delta
  **-0.026115151665483838** is above the threshold (`-0.026115 > -0.08`), so
  aggregate `result=NO-GO`, `threshold_met=false`, `problems=[]`,
  `resume_valid=true`, `slices_valid=true`.
- Final per-domain `fresh_macro_nll` slices: code 0.8455987484, fineweb_edu
  2.7284797933, math 0.9653351391, smoltalk 1.5219572410, ultrachat
  1.9480404239, wikitext 2.6777808256; all slices finite/valid.
- Final checkpoint: `checkpoints/s4_126m/model.pt`, 1,159,346,768 bytes,
  SHA-256 `2a52636f04002de1fc1a0dbcb97dc051b029e10c21e66ce5f5226937aaa12193`,
  step 45,777, seen 6,000,082,944; SHA matches `checkpoint_meta.json`.
- Resume binding: `baseline_artifacts_root` = S2 recovery archive artifacts;
  `required_from_phase=s2_126m`, `start_step=19317`, `start_seen=2531917824`,
  `resume_start_sha256=5b2ee3f6...`, `final_sha_ok=true`,
  `sha_binds_baseline_checkpoint=true`.

## Evidence and archive plan

- Watch receipt: `%TEMP%\opencode\scale_protocol_watch\s4_126m\s4_126m_watch_done.json`
  (`status=complete`, `aggregate_result=NO-GO`, `pod_removed_verified=true`,
  `lium_ps_absent=true`).
- Aggregate: `%TEMP%\opencode\scale_protocol_watch\s4_126m\aggregate_s4_126m.json`
  (SHA-256 `58532b3db112a67622c576e99c06fa59ee30fa55b130caf1c27ac704626513db`).
- Local out-dir: 23 files, 1,160,229,738 bytes (includes checkpoint).
- **Storage Box archive (verified):** uploaded to
  `/atomzero-archive/2027-01-01/scale_protocol_s4_126m` (`ok:true`, 23 files /
  1,160,229,738 bytes); recursive remote SHA-256 verification `ok=true` at
  `2027-01-01T12:32:28Z` (23/23 files, 6/6 dirs, zero size/SHA mismatches).
  Receipt: `docs/STORAGE_2027-01-01.md`.
- No promotion/claim follows from this NO-GO; S4 is complete and the pod is
  gone. S4 was optional continuation; the S2 63M→126M PASS remains the
  scale-protocol decision on record.
