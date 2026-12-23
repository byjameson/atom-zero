# RESULT: Cava Agent self-maintenance gate v394 - 1/1 FAIL

Status 2026-12-23: v394 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model produced a 77-line diff with no edit errors, but the result did not satisfy the hidden tests. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `80600378` (package commit `a7dcdebe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/relations.py:extract_relations:lines:194:204`.
  Contract: Relation entity identity uses Turkish-aware `_fold()` (`morphology.turkish_lower`): U+0130 (`İ`) and ASCII `I` both fold to `i`. Entity filtering and `relation_path` use `_fold()`; dedup and sort keys must use the same identity.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v394/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates24` / `gentle-hawk-d4` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 131.9 s; wall 182.4 s; model calls 4, edit steps 1, errors `[]`, diff_lines 77.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/relations.py` (dedup and sort keys use `_fold()`); hidden tests placed in
  NEW separate file `tests/test_relations_turkish_fold_dedup_sort.py`.
- Targeted tests: `tests/test_relations*.py` **27 passed** (existing + 11 hidden).
- Real-issue tally after v394: **183/372**.

Artifacts: `data/cava_selfmaint_v394/results/`; session summary `tmp/unattended_v392_395.json`.
