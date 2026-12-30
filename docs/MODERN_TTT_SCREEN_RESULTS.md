# Modern+Muon + TTT Residual Stack - 63M Screen Results

Date: 2026-12-29 (UTC). Status: **SCREEN COMPLETE - `NO-GO` (no candidate selected; no confirmation launched)**.

This is the single-seed Phase A screen of the pre-registered Modern+Muon + TTT
residual stack protocol (`docs/MODERN_TTT_SCREEN_PREREG.md`). It compares the
Modern+Muon 63M control against two capacity-matched test-time-training (TTT)
residual-stack variants. **Neither TTT arm reached the frozen screen gate; both
were also slower and used more GPU memory than control.** The pre-frozen Phase B
confirmation configs (`research/modern_ttt_confirm_ttt_2l_config.json`,
`research/modern_ttt_confirm_ttt_4l_config.json`, seeds 20270402-20270404) were
**not run and must not be run** because the screen selected no candidate.

## Protocol (frozen before launch)

- Package branch `research/modern-ttt-screen`; package freeze commit `41fc6c35`
  and frozen-bundle receipt commit `9adc46aa16` (HEAD used by the run; the
  `source_commit` recorded in run metadata is
  `1e6f424f6c53ebfe8ad342ac0e8811ab1b1a200e`).
- Pre-registration `docs/MODERN_TTT_SCREEN_PREREG.md`, LF SHA-256
  `2259f8b3e1b561cdb4386d001db05ac563be41b685d088768a17bc517224b8c8`.
- Screen config `research/modern_ttt_screen_config.json` (37,828 B), raw/LF
  SHA-256 `f01e175cdbb2dd085ad073115a3f4642a3b528a4648597ab96a12ae74848f1fc`,
  canonical SHA-256
  `c27e4d2013e8c4c9a7582857bd9424f9a3cd2594078285785a31c381c6b50484`.
- Base config `research/modern_ttt_config.json` (12,399 B) raw/LF
  `a53d95c79376abad5ade93d7b9ab2c99ef79f34a03132aff7ff8d53b6e02d309`,
  canonical `3d4c28225cf97892d73f77b1757b7f389e44bdd21f423fc4d0f2c3936f3df8c4`.
- Pre-frozen confirmation configs (unused): `ttt_2l` raw/LF
  `f6f8642a81978ef0a366603f9d24767282382da4114277d263186f1d279a0a18`
  / canonical
  `1987c97667a35397dfd4104a1152d943001ed34a57728dafc11b8e716b827cce`;
  `ttt_4l` raw/LF
  `05159fdd71f862995ac98ec96c7d655297d8c2515bd3344fe60aab143034c4a2`
  / canonical
  `120099dfb380375a69afe5e7b35d3b3aa5250f7b35401b6ad2426bf324f234af`.
- Frozen bundle `modern_ttt_bundle.tar` 418,043 B SHA-256
  `55f1aae9322a33d48689ec892569662123f4af3e54fc551e45ea51b93b130fb0`,
  pins SHA-256 `a80e8f20764ddd1db3b4b42fa3f0cd870dc53df8da68b637081ac6bae4232ad5`;
  build meta `292ecec5e67fefd44876a6a53d8bc2e950d4250626b0326d25673ce86923f2d5`.
- Runner/watcher/schema/aggregate LF SHA-256:
  `modern_ttt_runner.py` `a2bc9df51782bbc6021e624be9a60c69a85e01b4476d51023f1508f846c9cc37`,
  `modern_ttt_watch.py` `c9e0f0780ca4cdd8ec80a8e4b8b887ba1ff440a7d21123263d032300abcacf73`,
  `modern_ttt_schema.py` `7b326733e51a3db068c17a61ce60db95fd3915c2df9cd4267fa9690325d2551d`,
  `modern_ttt_aggregate.py` `9ec7b683af8b3afe7e1b2163363c3a8647ba21525eb3bb8953690247021ac513`.
- Model: 8 layers, dim 768, 12 heads, ff 2048, Modern+Muon recipe; control
  `--modern-block --optimizer muon` (63,027,047 params); `ttt_2l` adds TTT
  residual stacks on layers 0 and 4 (ff reduced to 1721, 63,022,463 params);
  `ttt_4l` adds TTT residual stacks on layers 0, 2, 4, 6 (ff reduced to 1394,
  63,017,879 params). All arms inside the frozen 1.0% capacity tolerance of
  the dense reference baseline (63,389,184 params): control -0.571291%,
  `ttt_2l` -0.578523%, `ttt_4l` -0.585755%.
- Recipe: 3,052 steps / 400,031,744 tokens seen per run, eval on the frozen
  63M evaluation slice; corpus 1,000,000,000 bytes / 500,000,000 tokens
  SHA-256 `ee24177e0309033c7b5e0231e92bee9bf7b40b7ed155cbfa2453a205e70e428e`.
- Screen seed: `20270401` (fresh-slice block; screen and confirmation seeds
  disjoint). Screen gate: candidate delta vs control eval loss `<= -0.01 nats`
  (float tolerance `1e-12`); practical tie threshold 0.005 nats.

## Screen result (seed 20270401, 3/3 runs VALID)

| Run | Params | Eval loss (nats) | Delta vs control | BPB | Tok/s | Train wall (s) | Peak mem (MiB) | Valid |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `modern_muon_control_s20270401` | 63,027,047 | 2.940786026418209 | - | 1.1023629274 | 165,043 | 2,423.8 | 9,116 | yes |
| `ttt_2l_s20270401` | 63,022,463 | 2.941331412643194 | **+0.0005453862 nats** | 1.1025673672 | 112,853 | 3,544.7 | 10,644 | yes |
| `ttt_4l_s20270401` | 63,017,879 | 2.9541433975100517 | **+0.0133573711 nats** | 1.1073699801 | 88,949 | 4,497.3 | 11,692 | yes |

Perplexity: control 18.930721, `ttt_2l` 18.941048, `ttt_4l` 19.185282.
Candidate/control throughput ratios: `ttt_2l` 0.684x, `ttt_4l` 0.539x; peak
memory 1.168x and 1.283x of control.

## Gate outcome: `NO-GO`

- `integrity_ok=true`, `final_validation_problems=[]`, `no_data_runs=[]`,
  `n_runs_valid=3 / n_runs_total=3`.
- Conditions: `all_3_runs_valid=true`, `config_valid=true`,
  `ttt_2l_passed=false`, `ttt_4l_passed=false`, `candidate_selected=false`
  (threshold `-0.01 nats` vs control; both deltas are positive).
- `verdict="NO-GO"`, `gate_pass=false`, `selected_candidate=null`,
  `selected_arm=null`, `tie_break_applied=false`.
- `selection_reason`: "neither ttt_2l nor ttt_4l reached the -0.01 nats screen
  threshold versus control".
- Phase B confirmation configs (seeds 20270402-20270404, 6 paired runs each)
  remain frozen and **unlaunched**; no confirmation artifacts exist.

## Interpretation

At the capacity-matched 63M Modern+Muon surface, adding TTT residual stacks did
not reduce evaluation loss. The two-layer variant was essentially flat
(+0.00055 nats, 10.5x smaller than the practical-tie band and inside seed
noise), and the four-layer variant lost 0.0134 nats. Both arms paid a large
throughput and memory penalty for no loss benefit. Consistent with the
saturated 63M structural surface (recent non-config branches failing the same
frozen gate), the TTT residual stack is closed at this scale and is not
promoted to 3-seed confirmation. This is a single-seed screen negative; it
makes no claim about TTT at other scales or stacks, and the earlier dense-stack
TTT confirmation PASS is a different stack and is not evidence here.

## Verification evidence (independent finalization, local CPU only)

- Local verification: **68/68 checks passed** (manifest 33/33 files recursive
  size + SHA-256, checkpoint + training-evidence entries, results tarball size
  + SHA-256, config raw/canonical hashes, summary gate + deltas + capacity,
  per-run `eval.json`/`run.json` agreement, watch-done fields, confirmation
  configs phase/seeds and absence of confirmation artifacts).
- Summary `modern_ttt_screen_summary.json` 65,668 B SHA-256
  `85a94d0f0a7e9773599e27290c8fca35fb30b758b86741da58227e0b5fa9d312`;
  watch done `modern_ttt_screen_watch_done.json` 10,558 B SHA-256
  `04a46b62508d980ba40eeb15e863f15d33cc2b8fe0dddd4c7f309c11a21e22e3`;
  artifact manifest `modern_ttt_screen_artifacts_manifest.json` 9,637 B
  SHA-256
  `3d728cb16c4abe7c2d0cfb3fd30c56f9ac155ec1da22d1c752a99b281674e0ba`.
- Results tarball `modern_ttt_screen_results.tar.gz` 1,473,715,066 B SHA-256
  `d59dd5258f09357aecc8bb921bea656d8623073dffddc876ba54ffce29e41c62`;
  extracted 33 files / 1,590,495,831 B (3 checkpoints + 3 training logs +
  eval/run/status artifacts + pod summary), 33/33 SHA-verified.
- Source manifest SHA-256
  `f3a81d66be3193607b2991ed0d153be4a8e17dbe1a0782ecf7e3291ba3678efe`.
- Watcher: `WATCH_START` 2026-12-29T19:15:19Z; training finished
  22:18:22Z; download ok 22:48:05Z (1,473,715,066 B); extraction 22:48:34Z;
  pod `atomzero-modernttt` (`noble-eagle-b6`, id
  `582505dc-96b5-431c-9b2e-b898e47a6b12`, ip 105.30.48.146) removed
  22:48:47Z and absence verified via `lium ps --json`
  (`pod_removed_verified=true`, `recovered_local=false`); aggregate rc=0
  22:48:50Z. No pod launch/mutation was performed by finalization.
- Active pods after finalization: only `atomzero-ema-confirm` and
  `atomzero-scale126m-s2-63m` (unrelated, untouched).
- `py_compile` rc=0, package tests `tests/test_modern_ttt_package.py` and
  `tests/test_modern_ttt_feature.py` retained from the frozen package.

## Artifacts and archive

- Local retained evidence under
  `%TEMP%\opencode\`: summary, watch done/log/stdout/stderr, aggregate log,
  artifact manifest, results tarball, extracted
  `modern_ttt_screen_artifacts\`, bundle tar + sha + build meta + build report.
- Archived to Hetzner Storage Box (recursive SHA-256 verified) under
  `/atomzero-archive/2026-12-29/modernttt_screen_artifacts` (33 files,
  1,590,495,831 B) and
  `/atomzero-archive/2026-12-29/modernttt_screen_result_meta` (results doc,
  receipt, summary, watch evidence, manifest, bundle/build files, configs).
  Manifest + ledger entry recorded in `docs/STORAGE_2026-12-29.md` and
  `research/results/modern_ttt_screen_finalization_receipt.json`.

## No-claim statement

Single-seed screen negative only. No candidate was selected, no confirmation
was run, and no release, capability, ASI/RSI, or Terminal-Bench claim is made.
