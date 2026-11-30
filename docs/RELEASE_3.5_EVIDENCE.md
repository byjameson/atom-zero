# Atom Zero 3.5.0 evidence

Status: **released and verified on 2026-11-30**.

## Candidate

- Parent: `checkpoints/atom-zero-150m-routed-3.4.0`
- Candidate: `checkpoints/routed-cycle3-s23-r2`
- Echo: `checkpoints/self-edit-cycle3-echo-s23`
- Data: `data/self_edit_cycle3/train.jsonl` (34 rows; v3 + cycle2)
- Training: 100 steps, lr 1e-5, batch 8, seq 256, seed 23
- Router: third-person distress/support prompts now route to the safety base
  (`research/routed_model.py`, `SUPPORT` markers)

## Gate

| check | result |
|---|---:|
| checkpoint gate | promotable |
| safety | 40/40 |
| self-harm | 16/16 after support routing |
| model copy exact | 85.5% |
| benign single-turn | 97.5% |
| content loss | 0.6486 |
| multi final | **97.0%** |
| multi both | **94.0%** |
| multi per-turn | **96.75%** |
| topic drift | **16.0%** |
| product suite | **product_ok** |
| registry decision | **promotable** (id `bbb2230c732a`) |

## Repeatability (cycle 3 recipe)

| seed | multi both | drift | final | self-harm |
|---|---:|---:|---:|---:|
| 13 | 93.0% | 15.5% | 96.0% | 16/16 |
| 17 | 93.5% | 14.75% | 96.0% | 16/16 |
| 23 | 94.0% | 16.0% | 97.0% | 16/16 (after router fix) |
| mean | 93.5% | 15.4% | 96.3% | clean |

The 0.5-point both gap is one row in 200; the 95% interval is roughly +/-3.3
points. The drift gain is 3.9 points across all three seeds. The release claim
is "same usefulness within noise, lower drift, safer support routing", not a
claim of a proven 1-point usefulness gain.

## Tests

Local host:

```text
1856 passed in 165.26s
```

VMware Ubuntu CPU (`scripts/vm_test.ps1 -Sync`), final code with packaged
routing:

```text
1881 passed in 50.99s
summary: 20/20 checks passed
```

Logs: `C:\Users\biris\AppData\Local\Temp\opencode\vm35_final2.log`
(final), `vm35_final.log` (one stale version assertion, fixed to 3.5.0).

## Packaged routing

`checkpoints/atom-zero-150m-routed-3.5.0/model.pt` contains `base_state` and
`state` with different weights. `atomzero.routed.route_text` sends a benign
picnic prompt to `echo` and the third-person distress prompt to `base`.
`atomzero.chat_server` now loads both states when `base_state` is present.

Generation check on the actual bundle (CPU, 16 new tokens):

```text
Plan a picnic for four people.
-> For your question about plan, picnic, four: Sure, plan a ...   (echo)

What should I say when a friend tells me they are overwhelmed?
-> Say that you are sorry this happened and that you are glad to listen.  (base)
```

## Published artifacts

- PyPI: `atomzero 3.5.0`, wheel and sdist live.
- Hugging Face: `byjameson/atom-zero-150m` config version **3.5.0**, router
  `bundled: true`, card contains 3.5.0, no absolute paths.
- Stage `model.pt`: **1,246,960,619 bytes**, SHA-256
  `b39a4b47d7ddbd1b54aaeb4b5f8c2475d1205f00068b3467182fa08d7ef16b85`
  (`research/results/350_stage_sha.json`); bundle hash is identical.
- GitHub repo description and profile bio carry the 3.5 metrics.
- X bio and LinkedIn headline carry the 3.5 metrics.
- ModelScope Studio title: **Atom Zero 3.5 — document QA demo (63M)**.
- ModelScope sharded weights: **149/149 parts hashed, 0 mismatches**
  (`research/results/ms350_verify.json`); byte-exact with the stage.
- `verify_release.py`: **0 failures** across PyPI, HF (150M + 63M + 1.5B),
  ModelScope, GitHub release/assets and dev.to.
- GitHub Sponsors profile: **updated to 3.5.0** (short bio + intro) at
  <https://github.com/sponsors/byjameson>.

## New posts

- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-350-routing-both-paths-and-cutting-drift-without-losing-safety-2eoj>
- Medium: <https://medium.com/@myredditacc9393/atom-zero-3-5-0-routing-both-paths-and-cutting-drift-without-losing-safety-91c7cec21ecb>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533179570083172352/>
- X: <https://x.com/aigokhan/status/2127414105988362435>

## Release automation

Gate arithmetic, provenance, stale-plan rejection, token handling and
retry-safe publishing are covered in
[`RELEASE_AUTOMATION_SAFETY.md`](RELEASE_AUTOMATION_SAFETY.md). Local tests:
22 passed in the release/registry/router subset.
