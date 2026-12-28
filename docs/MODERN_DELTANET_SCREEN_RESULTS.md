# Modern block + Gated DeltaNet stack single-seed screen - Results

Date: 2026-12-28. Status: **SCREEN COMPLETE - `PASS` (`integrity_ok=true`)**.
This is a **pre-registered single-seed screen only**: PASS promotes the
combined `modern_deltanet` stack to a separate multi-seed confirmation at the
frozen 400M-token recipe. It is not a release, confirmation, capability,
ASI/RSI or Terminal-Bench claim; publishing remains local-only.

## Frozen package and execution

- Branch `research/modern-deltanet-stack`; package frozen at commit
  `9d7a0ef0`, hardened fail-closed at `cb7b0522` (audit PASS; implementation
  pinned at `bd1fd001`). Pre-registration
  `docs/MODERN_DELTANET_SCREEN_PREREG.md`; config
  `research/modern_deltanet_screen_config.json` SHA-256
  `30a71e3fd1642aaf07e0a4b20e2e48bc7f40fd9ed88eb0a0826b9670e78317ed`
  (canonical JSON SHA-256
  `f52a9749feb7247566c3b8b6b76bbb9c3e175720cc4002a815752d535094f0ee`).
- Pod `atomzero-moderndeltanet` (`cosmic-orbit-19`, id
  `22ae1541-7833-409a-94b4-1db7b5f33c59`, ip `105.30.48.146`, port 20010,
  created 2026-12-28T01:19:44Z UTC, RTX 4090, $0.25/h, cap $2.50, TTL 10h,
  `/workspace/moderndeltanet_screen`). Watcher started 01:23:50Z; all four
  arms completed by 05:53:07Z; artifacts downloaded (90,639 B tar -> 39 files,
  506,689 B), aggregate exited 0 at 05:53:30Z, and `lium rm` removed the pod
  at 05:53:24Z (4.6h at $0.25/h). `lium ps` after removal showed no
  `atomzero-moderndeltanet` entry.
- Recipe: one fresh seed `20270101`, 4 sequential arms on one pod in frozen
  order (`dense`, `modern`, `deltanet`, `modern_deltanet`), 400,031,744
  tokens per arm, sequence 512, 3,052 steps, AdamW, frozen 1 GB corpus-v6
  shard; final evaluation on 64 held-out windows of 512 tokens. No per-arm
  tuning, no seed dropping and no outcome-driven retries.
- Summary JSON: `research/results/modern_deltanet_screen_summary.json`
  (91,223 B, SHA-256
  `2c8863a47245189479f211d0abb9b3d917cc511f44c2a1042f71fb171eb3390e`).
  Aggregate `generated_utc=2026-12-28T05:53:30Z`, `integrity_ok=true`,
  `problems=[]`, `n_runs_valid=4`, `n_runs_total=4`.

## Gate result

`overall.verdict = PASS`; `gate_pass=true`, `primary_gate_pass=true`,
`additivity_noninferior=true`, `primary_threshold_met=true`. All four frozen
conditions hold: all 4 runs VALID; config valid; `modern_deltanet` beats dense
by `-0.307939` nats (threshold `<= -0.01`); and `modern_deltanet` is
non-inferior to the better single-arm reference within the frozen `+0.01` nat
tolerance.

| Arm | Params | Delta vs dense | Eval loss | PPL | BPB | tok/s | Train wall (s) | Peak mem (MiB) | Status |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `dense` | 63,389,184 | 0 | 3.4025809243 | 30.0415 | 1.275468 | 230,194.4 | 1,737.8 | 7,041 | VALID |
| `modern` | 63,027,047 | -0.294399 | 3.1081823744 | 22.3803 | 1.165112 | 112,192.0 | 3,565.6 | 11,035 | VALID |
| `deltanet` | 63,388,840 | -0.235597 | 3.1669835374 | 23.7358 | 1.187154 | 83,862.3 | 4,770.1 | 14,219 | VALID |
| `modern_deltanet` | 63,390,761 | -0.307939 | 3.0946419798 | 22.0793 | 1.160036 | 72,256.2 | 5,536.3 | 16,303 | VALID |

Primary and additivity diagnostics:

- Primary: `modern_deltanet` `3.0946419798` vs `dense` `3.4025809243` =
  **-0.3079389445 nats** (frozen threshold `-0.01`).
- Reference arms: `modern` `3.1081823744` (best single arm) and `deltanet`
  `3.1669835374`. `modern_deltanet` vs `modern` = **-0.0135403946 nats**;
  vs `deltanet` = **-0.0723415576 nats**. Non-inferiority tolerance `+0.01`
  nats; `within_noninferiority_vs_modern=true`,
  `within_noninferiority_vs_deltanet=true`,
  `within_noninferiority_vs_best_single_arm=true`,
  `additivity_noninferior=true`, `diagnostic_status=NON_INFERIOR`.
- Capacity: every arm's actual `eval.json` params equals its exact expected
  count and all are within the frozen 1.0% tolerance of dense baseline
  63,389,184: `modern` `-362,137` (-0.571291%), `deltanet` `-344`
  (-0.000543%), `modern_deltanet` `+1,577` (+0.002488%, `ff=1870`).
- Reported for context only (not gate criteria): peak memory ratio vs dense
  `modern` 1.567x, `deltanet` 2.019x, `modern_deltanet` 2.315x; `tok_s`
  ratios vs dense ~0.333x, ~0.364x, ~0.314x respectively, with shared-GPU
  timing variance. `modern_deltanet` is slower per token as pre-registered.

## Interpretation (single-seed screen only)

Within this frozen one-seed screen, the combined `modern_deltanet` stack
clears both pre-declared gates: it improves on dense by 0.308 nats and is
0.0135 nats better than the best single arm (`modern`) rather than losing to
it, so the frozen additivity diagnostic is NON_INFERIOR rather than a
non-additive failure. Per the pre-registration this is a **PASS for the
screen**, promoting `modern_deltanet` to a separate pre-registered multi-seed
confirmation (suggested fresh seeds `20270102`-`20270104`, not part of this
package). No confirmation, release, capability, ASI/RSI or Terminal-Bench
claim is made here, and the seed is not dropped or reused. No Muon flags or
optimizer coupling were involved; TTT is disabled in this arm.

## Artifacts and audit trail

- Pod artifacts: 39 files, 506,689 B uncompressed
  (`moderndeltanet_screen_results.tar.gz` 90,639 B, manifest
  `moderndeltanet_screen_artifacts_manifest.json`); includes per-arm
  `run.json`, `eval.json`, `train_console.log`, `eval_console.log`,
  `pod_summary.json` and run statuses (checkpoints excluded by watcher design
  and verified in the manifest/log).
- Local watcher record: `moderndeltanet_screen_watch.log` and
  `moderndeltanet_screen_watch_done.json` (`ts=2026-12-28T05:53:30Z`,
  `aggregate_rc=0`, `summary_exists=true`,
  `summary_config_sha256=30a71e3f...8317ed`, `pod_removed_attempted=true`).
  The `lium rm` success path exits rc=1 on CLI quirk while printing
  `Removed 1 pod(s): cosmic-orbit-19`; `lium ps` after removal confirmed the
  pod was absent (other pods were unrelated concurrent runs).
- Frozen caveats: single-seed screen only; capacity deviations within 1.0%;
  additivity non-inferiority is part of the gate; wall/tok/s/peak memory are
  context not gates; NO-DATA fails closed and is never PASS.

## Frozen caveats (from the pre-registration / summary)

1. Single-seed screen only; a PASS starts a multi-seed confirmation, not a
   release or capability/ASI/RSI/Terminal-Bench claim.
2. Capacity caveat: `modern` is 63,027,047 (-0.571291%), `deltanet` is
   63,388,840 (-0.000543%), and `modern_deltanet` is 63,390,761 (+0.002488%)
   vs dense 63,389,184; all expected actual params must match exactly and lie
   within the frozen 1.0% tolerance.
3. Additivity non-inferiority is part of the screen gate: `modern_deltanet`
   must beat dense by 0.01 nats and be no worse than the better of
   `modern`/`deltanet` by more than 0.01 nats; a loss to a single-arm winner
   would be recorded as a non-additive negative result and block confirmation.
4. Modern block plus pure-PyTorch Gated DeltaNet is slower; wall time, tok/s
   and peak memory are reported for context, not gated.
5. A NO-DATA verdict fails closed and cannot be reported as PASS; failed or
   invalid runs and exact counts are kept.
