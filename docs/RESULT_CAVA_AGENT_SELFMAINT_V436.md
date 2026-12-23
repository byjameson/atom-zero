# RESULT: Cava Agent self-maintenance gate v436 - 0/1 FAIL

Status 2026-12-24: v436 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates35`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected by strict-region parsing (`region block does not parse: unterminated string literal`) and the final diff was incomplete/malformed, leaving hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `5850a22d` (package commit `94fca59b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:undo_delete_task_tag:lines:510:528`.
  Contract: `undo_delete_task_tag()` must treat non-finite session/snapshot ids as invalid (skip without raising) while restoring valid ids; already/skipped counts, audit events and existing error messages stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v436/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates35` / `zesty-eagle-70` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 160.7 s; model calls 3, edit steps 2, errors `["ValueError: region block does not parse: unterminated string literal (detected at line 39) (<unknown>, line 39)"]`, diff_lines 57.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/briefing.py` (adds `OverflowError` to both id-int except tuples in `undo_delete_task_tag`); hidden tests placed in
  new separate file `tests/test_briefing_undo_delete_task_tag_nonfinite_id_overflow.py`.
- Targeted tests: briefing/goal-flow pattern group (12 files including 10 hidden) **133 passed**.
- Real-issue tally after v436: **195/413**.

Artifacts: `data/cava_selfmaint_v436/results/`; session summary `tmp/unattended_v436_439.json`.
