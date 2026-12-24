# RESULT: Cava Agent self-maintenance gate v441 - 0/1 FAIL

Status 2026-12-24: v441 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates36`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `617d09df` (package commit `5b9cd092`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/defect_scan.py:scan_paths:lines:165:166`.
  Contract: `scan_paths()` must decode BOM-prefixed UTF-8 sources and report their findings like plain files; non-BOM syntax errors, clean files and existing duplicate/regex findings and CLI exit codes stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v441/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates36` / `zesty-lion-a8` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 93.7 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/defect_scan.py`
  (`scan_paths` reads with `encoding="utf-8-sig"`); hidden tests placed in
  new separate file `tests/test_defect_scan_scan_paths_bom_encoding.py`.
- Targeted tests: defect_scan pattern group (3 files including 11 hidden) **47 passed**.
- Real-issue tally after v441: **198/416**.

Artifacts: `data/cava_selfmaint_v441/results/`; session summary `tmp/unattended_v440_443.json`.
