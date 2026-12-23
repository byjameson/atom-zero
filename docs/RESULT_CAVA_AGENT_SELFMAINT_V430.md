# RESULT: Cava Agent self-maintenance gate v430 - 1/1 FAIL

Status 2026-12-24: v430 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model wrote `if not isinstance(max_per_kind, int) or max_per_kind <= 0`, which still accepts `bool` values because `bool` is a subclass of `int`; hidden bool-rejection tests failed (`ValueError: edit produced no change` was also recorded). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `17635e4a` (package commit `8bd6ebfd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/self_code.py:audit_tree:lines:187:188`.
  Contract: `audit_tree()` must reject non-int/bool/non-positive `max_per_kind` with `ValueError('max_per_kind must be positive')`; valid integer caps, root validation and findings stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v430/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates33` / `lunar-fox-53` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 69.8 s; wall 97.0 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 13.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/self_code.py` (`audit_tree` rejects bool/non-int/<1); hidden tests placed in
  new separate file `tests/test_self_code_audit_tree_max_per_kind_type.py`.
- Targeted tests: `tests/test_self_code*.py`, `test_self_improve*.py` **104 passed** (existing + 10 hidden).
- Real-issue tally after v430: **193/408**.

Artifacts: `data/cava_selfmaint_v430/results/`; session summary `tmp/unattended_v428_431.json` (stopped_reason `too-many-failures`, wall 512.2 s).
