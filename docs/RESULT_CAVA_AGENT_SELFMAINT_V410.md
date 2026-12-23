# RESULT: Cava Agent self-maintenance gate v410 - 1/1 FAIL

Status 2026-12-23: v410 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: region block does not parse: invalid syntax (<unknown>, line 1)`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `f5163c74` (package commit `a82195ee`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/freshness.py:main:lines:296:296`.
  Contract: JSON input whose parse raises plain ValueError (oversized integer literal) must print `input error: ...` and return 2; valid/malformed inputs and report output stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v410/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates28` / `calm-comet-27` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 104.3 s; wall 134.6 s; model calls 3, edit steps 2, errors `["ValueError: region block does not parse: invalid syntax (<unknown>, line 1)", "ValueError: region block does not parse: invalid syntax (<unknown>, line 1)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/freshness.py` (`except (OSError, ValueError)` around `json.loads`); hidden tests placed in
  new separate file `tests/test_freshness_main_oversized_int_json.py`.
- Targeted tests: `tests/test_freshness*.py` **46 passed** (existing + 11 hidden).
- Real-issue tally after v410: **187/388**.

Artifacts: `data/cava_selfmaint_v410/results/`; session summary `tmp/unattended_v408_411.json` (stopped_reason `completed`, wall 477.3 s).
