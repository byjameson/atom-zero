# RESULT: Cava Agent self-maintenance gate v307 - 1/1 PASS

Status 2026-12-22: v307 **passed 1/1** in the bounded unattended session; the single model edit fixed the targeted defect and all 14 hidden tests passed on the first attempt with no repair round. Run on Lium RTX 4090
(same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to
`http://127.0.0.1:18001/generate`). No capability claim follows.

- Base commit: `675035eb` (package commit `ef94a53f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed; reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/escalation.py:_format_timestamp:lines:324:327`. Contract: task `escalation_format_timestamp_utc_overflow`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v307/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 76.9 s; wall 105.2 s; model calls
  2, edit steps 1, `diff_lines: 16`,
  errors `[]`.
- Trace: Model edit wrapped `stamp.astimezone(timezone.utc)` in `try/except (OverflowError, OSError)` raising ValueError (diff_lines 16); all 14 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/escalation.py` `_format_timestamp` wraps `stamp.astimezone(timezone.utc)` in `try/except (OverflowError, OSError)` raising `ValueError("now is outside the supported UTC date range")`; hidden tests placed in NEW separate file `tests/test_escalation_format_timestamp_utc_overflow.py`.
- Targeted tests: tests/test_escalation.py tests/test_escalation_unit_number_overflow.py tests/test_escalation_format_timestamp_utc_overflow.py **96 passed** (82 prior + 14 hidden).
- Real-issue tally after v307: **139/285** (v306 138/284, v307 1/1 pass).

Artifacts: `data/cava_selfmaint_v307/results/`.
