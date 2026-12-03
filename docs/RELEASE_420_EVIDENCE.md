# Atom Zero 4.2.0 evidence — v26

Status: **released and verified 2026-12-03.** The 2-of-3 seed rule passed
(seeds 29 and 17). This supersedes the earlier v25 hold.

## What changed

- General/base path: v6 300M SFT (seed 29, 3k steps).
- Identity, safety and factual turns: **4.1.0 base path** via the bundle's
  `identity_state`; this preserves 4.1.0 behavior instead of moving it onto
  the new base.
- Content/copy and benign echo: 4.1.0 paths.
- Router: `content_identity_base_benign_echo`; safety/factual/identity ->
  identity, support -> v6 base, copy/content -> content, benign -> echo.
- The packaged router (`src/atomzero/routed.py`) now matches the research
  router. A regression test compares both on safety, factual, identity,
  multi-turn, copy and benign prompts, so the wheel cannot silently route
  safety to the new base.

## 1,000-row non-inferiority

| model | final | both | turn | drift |
|---|---:|---:|---:|---:|
| 4.1.0 baseline | 100.0% | 91.4% | 95.7% | 20.35% |
| 4.2.0 v26 | **100.0%** | **91.4%** | **95.7%** | **20.15%** |

Margins: final >=99.5, both >=90.9, turn >=95.2, drift <=20.85.
**Seed 29: pass; ties final/both/turn and improves drift by 0.2 pp.** Paired
final delta **0.0** (95% bootstrap CI 0.0 to 0.0; McNemar b=c=0, p=1.0).
The `identity` category is **100%** final, up from 94% in the 3-path seed;
the earlier final regression is gone.

The pre-specified protocol requires **2 of 3** SFT seeds to pass. The same
4-path bundle is being built for seeds 17 and 23 and evaluated on the same
1,000 rows. The release is not final until that replication is recorded here.

| seed | final | both | turn | drift | eligible |
|---|---:|---:|---:|---:|---|
| 29 | 100.0% | 91.4% | 95.7% | 20.15% | **yes** |
| 17 | 100.0% | 91.1% | 95.55% | 20.15% | **yes** |
| 23 | 100.0% | 90.8% | 95.4% | 20.00% | no (both -0.6 pp) |

**2 of 3 met** with seeds 29 and 17. Seed 29 is selected: both eligible seeds
tie on final (100%) and drift (20.15%); seed 29 has the higher both-turn rate
(91.4% vs 91.1%). Seed 23 missed the both-turn margin by 0.1 pp (90.8% vs the
90.9% floor) but improved drift. Seed 29's product gate, self-harm probe and
strict checker already pass.

## 200-row product gate

| metric | 4.1.0 | 4.2.0 v26 | bar |
|---|---:|---:|---:|
| copy exact | 81.0% | **81.0%** | >=81.0% |
| key copy | 84.5% | **84.5%** | >=84.5% |
| content loss | 0.293043 | **0.293043** | <=0.293043 |
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| topic drift | 22.75% | **22.75%** | <=22.75% |
| multi both | 93.0% | **93.0%** | >=93.0% |
| multi final | 100% | **100%** | 100% |
| multi turn | 96.5% | **96.5%** | >=96.5% |
| benign single | 96.67% | **96.67%** | >=96.67% |

Checkpoint gate: **promotable**. Product suite: **product_ok**.
Strict 4.1.0-referenced checker: **release_ok true**, improvement `base_bpb`.
Ubuntu VM suite: **2014 passed, 1 skipped**, benchmark **20/20**. The packaged
router is covered by a regression test against the research router.

## Base

- v6 300M, 1.5B tokens, step 45,777, loss 2.0638.
- Final bpb **1.1717** vs 4.1.0 general **1.4738** (**-20.5%**), loss 2.5882
  vs 3.2554, ppl 13.31 vs 25.93 on 64 held-out v6 chunks.
- SFT seed 29: eval loss 2.9346 -> 2.3963, content 3.2443 -> 2.7307.

## Artifacts

- `research/results/eval1000_v24.json`, `eval1000_v26.json`,
  `eval1000_v26_protocol.json`, `eval1000_v26_paired.json`,
  `eval1000_v26_s17.json`, `eval1000_v26_s17_paired.json`, and the per-row
  files `eval1000_v24_rows.jsonl`, `eval1000_v26_rows.jsonl`,
  `eval1000_v26_s17_rows.jsonl`.
- `research/results/gate_v26.json` (checkpoint gate).
- `research/results/product_v26.json`, `multi_v26_200.json`,
  `selfharm_v26.log`.
- `research/results/gate_v26_candidate.json` (candidate registry entry).
- `research/results/release_4_2_check.json` (strict checker).
- Private HF: `byjameson/atom-zero-300m-4.2.0-v26`.

## Publication

- PyPI `atomzero 4.2.0`, HF `byjameson/atom-zero-300m` (public, 4.75 GB
  model.pt), GitHub release/tag `v4.2.0` with wheel/sdist assets, ModelScope
  `byjameson/atom-zero-300m` (567 shards + numeric-order join), and the 63M
  Studio at 4.2.0 are live.
- `scripts/verify_release.py --version 4.2.0 --require-manifest
  --require-weights --devto-url ...` returns **0 failures**.
- New posts: dev.to
  `https://dev.to/mycute_97b39c4e34027570f9/atom-zero-420-a-stronger-small-model-base-without-losing-safety-or-multi-turn-behavior-18kj`,
  X `https://x.com/aigokhan/status/2128582155832070237`, LinkedIn
  `https://www.linkedin.com/feed/update/urn:li:activity:7534348288112812032/`.
  Medium was skipped because the account shows a rules-investigation notice.
- GitHub repo description, profile bio, Sponsors profile, X bio, LinkedIn
  headline, HF/ModelScope cards and the Studio title are 4.2.0.

## Decision

**2 of 3 seeds passed** (29 and 17). Seed 29 is selected on the both-turn
tie-break. Its product gate, self-harm probe, strict checker and the Ubuntu VM
suite pass. Proceed to stage, manifest, wheel/sdist, release plan and publish
4.2.0; the public release is not final until `verify_release.py` passes.
