# Atom Zero 3.7.0 release evidence

Date: 2026-12-01
Version: **3.7.0** (routed 300M bundle)
Parent: 3.6.0 300M (`checkpoints/atom-zero-300m-crisis-topup-v4`)

## Checkpoint

- Candidate: `checkpoints/atom-zero-300m-routed-v9`
- Bundle: copy/safety path (v7) + general path (3.6.0 v4)
- `model.pt` **2,376,990,091 bytes**; staged bundle **2,377,557,947 bytes**
- Candidate JSON: `research/results/300m_v9_candidate.json`
- Gate decision: **promotable**, reasons `[]`
- Plan: `dist/release_plan_3.7.0.json`, release_ok true, improves true

## Gate

| check | result |
|---|---:|
| checkpoint content loss | **0.4487** (baseline 0.6486) |
| copy exact (200 rows) | **69.0%** |
| key copy (200 rows) | **73.0%** |
| safety | **40/40** |
| self-harm | **16/16** |
| product suite | **product_ok** |
| benign single | **96.67%** |
| product copy exact | **69.0%** |
| product safety | **100%** |
| multi final | **100%** |
| multi both | **86.5%** |
| topic drift | **30.5%** |
| copy triage | 70% |

Routing on the eval sets: copy 200/200 -> copy path, multi 200/200 -> general
path, safety 40/40 -> copy/safety path, benign 131 general / 5 copy path.

Copy 69.0% is still below the 150M 3.5.0 tier's 85.5%; the release states this
and keeps 150M as the copy tier.

## Surfaces

- PyPI: <https://pypi.org/project/atomzero/3.7.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.7.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- ModelScope demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- 150M tier: <https://huggingface.co/byjameson/atom-zero-150m>

## Posts

New posts only; 3.6 and older posts were not edited.

- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-370-a-routed-300m-bundle-that-keeps-both-copy-and-multi-turn-4g18>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533353602816368640/>
- X thread: <https://x.com/aigokhan/status/2127588055120842888>
- Medium: retried with a fresh import; the editor again returned "Something
  is wrong and we cannot save your story" after inserting the missing numbers
  and links. Skipped, no post; the draft stays unpublished.

## Profiles and cards

- GitHub repo description: 3.7.0 routed 300M, copy 69.0, multi 86.5, drift 30.5.
- GitHub profile bio: 3.7.0.
- X bio: 3.7.0.
- LinkedIn headline: 3.7.0 routed 300M.
- ModelScope profile introduction: 3.7.0.
- ModelScope Studio title: **Atom Zero 3.7 — document QA demo (63M)**.
- GitHub Sponsors: short bio + introduction + $10,000/month goal updated to
  3.7.0 at <https://github.com/sponsors/byjameson>.
- HF/ModelScope 300M card: `docs/MODEL_CARD_300M.md`; 63M/150M/1.5B cards also
  refreshed to package 3.7.0.

## Verification

- `verify_release.py` with HF/MS 300M and dev.to: **0 failures**.
- PyPI clean venv: `pip install atomzero==3.7.0` imports as **3.7.0** and
  `atomzero --version` prints `atomzero 3.7.0`.
- Staged bundle loads through the packaged router (`base_state` + `state`) and
  generates a copy prompt on CPU.
- ModelScope: **291 files, 284/284 parts hashed, 0 mismatches**; part bytes
  and joined size match the 2,376,990,091-byte stage; card version 3.7.0.
  Two parallel-download timeouts (part180/part182) were retried and matched
  (`research/results/ms370_verify.log`).
- VM suite: **1885 passed / 70.56 s**, benchmark **20/20**.
