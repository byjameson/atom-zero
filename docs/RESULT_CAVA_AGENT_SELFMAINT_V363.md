# RESULT: Cava Agent self-maintenance gate v363 - 1/1 PASS

Status 2026-12-23: v363 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit applied strict UTF-8/UTF-8-SIG decoding and all 8 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `a7b987b9` (package commit `4dd7a16a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/growth_report.py:_load_json:lines:42:60`. Contract: `growth_report_load_json_invalid_utf8`.
- Hidden tests: 8 collected tests in `data/cava_selfmaint_v363/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates17` / `eager-wolf-2f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 68.3 s; wall 106.6 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 4 failed / 4 passed; first edit (diff_lines 27) strictly decoded UTF-8/UTF-8-SIG and passed 8/8 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/growth_report.py`; hidden tests placed in
  NEW separate file `tests/test_growth_report_load_json_invalid_utf8.py`.
- Targeted tests: `tests/test_growth_report*.py` **25 passed** (existing + 8 hidden).
- Real-issue tally after v363: **168/341**.

Artifacts: `data/cava_selfmaint_v363/results/`.
