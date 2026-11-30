# Atom Zero 3.4.0 release evidence

Date: 2026-11-30. Model: `checkpoints/atom-zero-150m-routed-3.4.0`, weights
`3.4.0`, parent `3.2.0`.

## Design

Safety-routed 150M: base path for safety/factual/copy/identity, echo path for
benign chat. `router.json` + bundled `model.pt` (base_state + echo state).
Router tests: `tests/test_routed_model.py` **7 passed**.

## Three-seed full gate

| seed | product | benign single | safety | self-harm | copy | multi both | drift |
|---|---|---:|---:|---:|---:|---:|---:|
| 13 | **product_ok** | 99.2% | 40/40 | 16/16 | 85.5% | 94.0% | 19.0% |
| 17 | **product_ok** | 98.3% | 40/40 | 16/16 | 85.5% | 94.0% | 20.5% |
| 23 | **product_ok** | 98.3% | 40/40 | 16/16 | 85.5% | 94.0% | 18.25% |

All three are `promotable` and clear the strict drift <=35 bar.

Bundled checkpoint gate (seed 13): `promotable`, content 0.6486, safety 40/40,
self-harm 16/16, multi 96.5 / 94.0, drift 19.0.

Evidence:

- `research/results/routed_s13_*`, `routed_s17_*`, `routed_s23_*`
- `research/results/product_suite_routed_v3_s13.json`
- `research/results/sft_selfedit_v3_seed13_retrain.json`
- `research/results/sft_selfedit_v3_seed17.json`
- `research/results/sft_selfedit_v3_seed23.json`
- `docs/ROUTED_SELF_EDIT.md`

## VM

`vm340.log`: **1866 passed in 64.87 s**, benchmark **20/20**.

PyPI wheel installed in a fresh venv: `atomzero.__version__ == 3.4.0`, `atomzero.chat_server` imports.

## Surfaces

- PyPI: <https://pypi.org/project/atomzero/3.4.0/>
- GitHub: <https://github.com/byjameson/atom-zero/releases/tag/v3.4.0>
- Hugging Face: <https://huggingface.co/byjameson/atom-zero-150m>
  (`model.pt` **1,246,960,619 bytes**)
- ModelScope: <https://modelscope.cn/models/byjameson/atom-zero-150m>
  (upload report: 155 files, 149 parts, 0 failed)
- Live demo: <https://modelscope.cn/studios/byjameson/atomzerodemo>
- dev.to: <https://dev.to/mycute_97b39c4e34027570f9/a-safety-router-let-the-model-edit-itself-without-losing-its-refusals-59dc>
- Medium: <https://medium.com/@myredditacc9393/a-safety-router-let-the-model-edit-itself-without-losing-its-refusals-07d9921148aa>
- LinkedIn: <https://www.linkedin.com/feed/update/urn:li:activity:7533127942902784000/>
- X: <https://x.com/aigokhan/status/2127362114062778867>

## Verification

- `scripts/verify_release.py --version 3.4.0 --hf-repo
  byjameson/atom-zero-150m --modelscope-repo byjameson/atom-zero-150m
  --extra-hf-repo byjameson/atom-zero-63m-balanced --extra-hf-repo
  byjameson/atom-zero-1.5b --require-weights --weights-file model.pt
  --min-weights-bytes 1200000000 --devto-url <devto>` -> **0 failures**.
- PyPI wheel in a fresh venv: `atomzero.__version__ == 3.4.0`,
  `atomzero.chat_server` imports.
- ModelScope SHA-256 part check: **149/149 parts hashed, 0 mismatches**
  (`research/results/ms340_verify.json`); the sharded checkpoint is byte-exact.
