# RESULT: Cava Agent self-maintenance gate v386 - 1/1 FAIL

Status 2026-12-23: v386 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The second edit attempt was rejected with `ValueError: edit produced no change`, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `5ac01406` (package commit `94ed0d65`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/evaluation.py:verify_archive:lines:258:260`.
  Contract: `evaluation_verify_archive_gate_id_non_hex` — `archive_report` derives `gate_id` as the first 16 lowercase hex characters of a SHA-256 digest; `verify_archive` must accept valid archive entries and reject gate IDs that are not 16 lowercase hexadecimal characters.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v386/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates22` / `golden-raven-ba` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 113.6 s; wall 172.2 s; model calls 3, edit steps 2, errors `['ValueError: edit produced no change']`, diff_lines 20 (not passing hidden).
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/evaluation.py`; hidden tests placed in
  NEW separate file `tests/test_evaluation_verify_archive_canonical_hex_gate_id.py`.
- Targeted tests: `tests/test_evaluation*.py` **71 passed** (existing + 11 hidden).
- Real-issue tally after v386: **179/364**.

Artifacts: `data/cava_selfmaint_v386/results/`.
