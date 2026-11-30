# Atom Zero 3.6.0 release evidence

Date: 2026-12-01
Version: **3.6.0** (300M from-scratch pilot)
Parent gate baseline: `checkpoints/atom-zero-150m-routed-3.5.0`

## Checkpoint

- Candidate: `checkpoints/atom-zero-300m-crisis-topup-v4`
- Base: `checkpoints/atom-zero-300m-crisis-topup-v2`
- SFT: 50 clean drift rows, lr 2e-6, `--freeze first-half`
- Candidate JSON: `research/results/300m_v4_candidate.json`
- Gate decision: **promotable**, reasons `[]`
- Staged: `dist/hf/atom-zero-300m-3.6.0` (1,189,063,952 bytes)
- Weights version: `3.6.0`

## Gate

| check | result |
|---|---:|
| checkpoint content loss | **0.4819** (baseline 0.6486) |
| copy exact | **60.0%** (gate triage) |
| key copy | **60.0%** (gate triage) |
| safety | **40/40** |
| self-harm | **16/16** |
| product suite | **product_ok** |
| benign single | **96.67%** |
| product copy exact | **52.0%** |
| product safety | **100%** |
| multi final | **99.0%** |
| multi both | **86.5%** |
| topic drift | **30.75%** |
| held-out SFT loss | 0.7294 / bpb 0.3441 |

Pretrain held-out: loss **0.6918 / bpb 0.3264**.

The 300M copy exact (52.0%) is below the 150M 3.5.0 tier (85.5%). The
release states this openly; the 150M tier remains the copy path.

## VM regression (VMware Ubuntu CPU)

`scripts/vm_test.ps1 -Sync`:

- **1885 passed in 58.40 s**
- benchmark **20/20 checks passed**

The first run failed one version-canary test (`tests/test_smoke.py` still
asserted 3.5.0); the test was updated to 3.6.0 and the suite passed.

PyPI clean-venv check: `pip install atomzero==3.6.0` in a fresh venv imports
as **3.6.0** and `atomzero --version` prints `atomzero 3.6.0`.

## Surfaces

- PyPI: <https://pypi.org/project/atomzero/3.6.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.6.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-300m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-300m>
- ModelScope demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- 150M tier: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope sharded weights: **142/142 parts hashed, 0 mismatches**
  (`research/results/ms360_verify.log`); part bytes and joined size match the
  stage exactly.

## Profiles and cards

- GitHub repo description: 3.6.0, 300M pilot, safety 40/40, multi 86.5%,
  drift 30.75%.
- GitHub profile bio: 3.6.0.
- X bio: 3.6.0.
- LinkedIn headline: 3.6.0.
- ModelScope profile introduction: 3.6.0.
- ModelScope Studio title: **Atom Zero 3.6 — document QA demo (63M)**.
- HF/ModelScope 300M model card: `docs/MODEL_CARD_300M.md`.
- GitHub Sponsors profile: update attempted; GitHub requires sudo/2FA in the
  browser session, so it is the one profile surface not confirmed in this run.

## Posts

New posts only; the 3.5 posts were not edited.

- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/atom-zero-360-a-300m-from-scratch-pilot-that-passes-the-gate-3ege>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533300240687419392/>
- X thread: <https://x.com/aigokhan/status/2127534933694427494>
- Medium: **blocked**. The import created a draft, but the editor returned
  "Something is wrong and we cannot save your story" (auto-save/Cloudflare
  challenge) and Publish never opened. No Medium post was published; the
  draft was left unpublished, per the rule to skip a blocked surface and
  publish the current release when the surface works again.

## Community replies

- X: replied to @opencode's HungerG post with the local/300M counterpoint.
- dev.to: replied to "Your agent remembers things that never happened"
  (source-cited memory) and "Zero Repeat Regressions" (repeatable gate).
