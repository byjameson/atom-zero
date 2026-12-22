# RESULT: Cava Agent self-maintenance gate v325 - 1/1 PASS

Status 2026-12-22: v325 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `cd485e93` (package commit `6b024bb4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/proactive.py:_parse_datetime:lines:103:107`.
  Contract: task `proactive_parse_datetime_offset_overflow`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v325/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 55.1 s; wall 84.6 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit added `(OSError, OverflowError)` to the ISO parse except
  tuple (diff_lines 13); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/proactive.py`; hidden
  tests placed in NEW separate file
  `tests/test_proactive_parse_datetime_offset_overflow.py`.
- Targeted tests: `tests/test_proactive.py
  tests/test_proactive_parse_datetime_offset_overflow.py` **44 passed** (29
  prior + 15 hidden).
- Real-issue tally after v325: **151/303** (v324 150/302, v325 1/1 pass).

Artifacts: `data/cava_selfmaint_v325/results/`.
