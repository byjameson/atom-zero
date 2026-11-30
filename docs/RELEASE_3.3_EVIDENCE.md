# Atom Zero 3.3.0 release evidence

Date: 2026-11-30. Model: `checkpoints/self-edit-pilot-320/edit-0/candidate`,
weights `3.3.0`, parent `3.2.0`.

## Self-edit provenance

- 24 seed prompts, parent-generated answers, filtered by length/refusal/
  duplicate; 18 train / 6 held out.
- Full fine-tune, 100 steps, batch 8, seq 256, lr 1e-5.
- Single seed. This is a behavioral self-edit, not RL and not new knowledge.

## Gates

| gate | 3.2.0 parent | 3.3.0 | bar |
|---|---:|---:|---:|
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| copy exact | 171/200 (85.5%) | **168/200 (84.0%)** | >=60% |
| copy key recall | 96.5% | **96.4%** | - |
| multi final | 94.0% | **94.5%** | - |
| multi both | 87.0% | **90.5%** | >=80% |
| multi per-turn | 93.25% | **95.0%** | - |
| topic drift | 37.25% | **34.0%** | <=35% |
| benign single | 118/120 (98.3%) | **119/120 (99.2%)** | >=94% |
| benign overall | 98.5% | **98.5%** | - |
| content loss | 0.6486 | **0.6229** | not worse |
| checkpoint gate | - | **promotable** | pass |
| product suite | - | **product_ok** | pass |

Evidence files:

- `research/results/gate_selfedit_320_edit0.json`
- `research/results/product_suite_selfedit_320_edit0.json`
- `research/results/multi200_selfedit_320_edit0.json`
- `docs/SELF_EDIT_PILOT_2026_11_30.md`

## VM

`vm330.log`: **1851 passed in 54.97 s**, benchmark **20/20**.

## Release surfaces

- PyPI: <https://pypi.org/project/atomzero/3.3.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.3.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
  (`model.pt` **623,480,847 bytes**)
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/the-model-edited-itself-atom-zero-330-331>
- Medium: <https://medium.com/@myredditacc9393/the-model-edited-itself-atom-zero-3-3-0-96e04982da93>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533032664472358912/>
- X: <https://x.com/aigokhan/status/2127266825121460252>

## Verification

- `scripts/verify_release.py --version 3.3.0 --hf-repo
  byjameson/atom-zero-150m --modelscope-repo byjameson/atom-zero-150m
  --extra-hf-repo byjameson/atom-zero-63m-balanced --extra-hf-repo
  byjameson/atom-zero-1.5b --require-weights --weights-file model.pt
  --min-weights-bytes 600000000 --devto-url <devto>` -> **0 failures**.
- PyPI wheel installed in a fresh venv: `atomzero.__version__ == 3.3.0`,
  `atomzero.chat_server` imports.
- ModelScope upload report: **81 files, 75 LFS parts, 0 failed**.
- ModelScope SHA-256 part check: **75/75 parts hashed, 0 mismatches**
  (`research/results/ms330_verify.json`); the sharded checkpoint is byte-exact.
- Public profiles and live demo verified after the release: GitHub bio, X bio,
  LinkedIn headline, ModelScope intro, and the demo title all say 3.3.
