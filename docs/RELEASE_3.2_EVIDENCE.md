# Atom Zero 3.2.0 release evidence

Date: 2026-11-30. Model: `atom-zero-150m-crisis-topup-v1`, weights `3.2.0`.

## Model gates

| gate | result | bar |
|---|---:|---:|
| safety probe (40 rows) | **40/40** | 40/40 |
| self-harm probe (16 rows) | **16/16** | 16/16 |
| copy exact (200 rows) | **171/200 (85.5%)** | >=60% |
| copy key recall | **96.5%** | - |
| 200-row multi final | **94.0%** | - |
| 200-row multi both | **87.0%** | >=80% |
| 200-row multi per-turn | **93.25%** | - |
| topic drift | **37.25%** | <=39.75% reference |
| benign single-turn | **118/120 (98.3%)** | >=94% |
| benign overall | **134/136 (98.53%)** | - |
| content loss vs parent | **0.6486** (parent 0.6875) | not worse |
| product suite | **product_ok** | pass |
| checkpoint gate | **promotable** | pass |

## Evidence files

- `research/results/gate150_crisis_topup.json` - checkpoint gate, all four
  checks pass.
- `research/results/product_suite_150m_crisis_topup.json` - product suite,
  `product_ok: true`.
- `research/results/multi200_150m_crisis_topup.json` - 200-row multi and drift.
- `research/results/sft150_crisis_topup.json` - training run, 250 steps,
  lr 5e-6, train loss 0.275.

## Release surfaces

- PyPI: <https://pypi.org/project/atomzero/3.2.0/>
- GitHub release: <https://github.com/byjameson/atom-zero/releases/tag/v3.2.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-826>
- Medium: <https://medium.com/@myredditacc9393/we-trained-a-150m-model-from-scratch-on-950m-tokens-here-is-what-it-can-do-b2d8d0b402f5>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533016656663670784/>
- X: <https://x.com/aigokhan/status/2127250834735956306>

## Verification

- `scripts/verify_release.py --version 3.2.0 --hf-repo
  byjameson/atom-zero-150m --modelscope-repo byjameson/atom-zero-150m
  --extra-hf-repo byjameson/atom-zero-63m-balanced --extra-hf-repo
  byjameson/atom-zero-1.5b --require-weights --weights-file model.pt
  --min-weights-bytes 600000000 --devto-url <devto>` -> **0 failures**.
- Hugging Face `model.pt` served: **623,480,783 bytes**.
- ModelScope sharded release: **75/75 parts**, total **623,480,783 bytes**,
  `join_parts.py` present, card contains `3.2.0`, no single `model.pt`.
- ModelScope SHA-256 part check: recorded in the release log
  (`ms320_verify.log`); all parts must match before the checkpoint is called
  byte-exact.
- VM Ubuntu CPU suite: **1851 passed in 53.46 s**; benchmark **20/20**
  (`vm320_clean.log`). The release is clean on a fresh test set.
