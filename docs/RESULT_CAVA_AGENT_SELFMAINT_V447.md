# RESULT: Cava Agent self-maintenance gate v447 - 0/1 FAIL

Status 2026-12-24: v447 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates37`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first attempt was rejected (`region block must contain statements, not a full function/class`); the second edit added literal mojibake `.replace("Ä°", "i")`-style replacements instead of Turkish-aware lowercasing, so hidden tests failed and the repair was rejected with `ValueError: edit produced no change`. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `adfd662a` (package commit `3d28f898`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive._matches:lines:165:171`.
  Contract: `_matches()` must fold haystack and needle with Turkish-aware lowercasing so dotted/ASCII I queries and fields (title/name/path) match consistently; ASCII queries, empty queries, tags and absent or None fields stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v447/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates37` / `eager-orbit-da` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 89.0 s; model calls 4, edit steps 2, errors `["ValueError: region block must contain statements, not a full function/class", "ValueError: edit produced no change"]`, diff_lines 15.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/weekly_reports.py`
  (`turkish_lower` on haystack and needle); hidden tests placed in
  new separate file `tests/test_weekly_reports_matches_turkish_dotted_i.py`.
- Targeted tests: weekly_reports pattern group (8 files including 11 hidden) **98 passed**.
- Real-issue tally after v447: **202/422**.

Artifacts: `data/cava_selfmaint_v447/results/`; session summary `tmp/unattended_v444_447.json` (3/4 PASS, wall 394.2 s, stopped_reason `completed`).
