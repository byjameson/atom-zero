# RESULT: Cava Agent self-maintenance gate v404 - 1/1 PASS

Status 2026-12-23: v404 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Body-only selector region fixed the strict-region rejection from v400-v403; the model replaced the IDs line with an isinstance(list, tuple) guard plus try/except, matching the contract.

- Base commit: `f0edd412` (package commit `65905179`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/briefing.py:_tag_audit_event_line:lines:574:574`.
  Contract: `_tag_audit_event_line()` must render a tag-audit event line without raising or inventing ids when `task_ids` is not a list/tuple: non-list/None/string/dict values are ignored (no `[#...]` suffix), while list/tuple task_ids and the rest of the line stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v404/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates27` / `golden-orbit-b0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 72.5 s; wall 96.3 s; model calls 2, edit steps 1, errors `[]`, diff_lines 20.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: same fix applied to `src/atomzero/briefing.py` (reference patch); hidden tests placed in
  new separate file `tests/test_briefing_tag_audit_event_line_non_list_task_ids.py`.
- Targeted tests: `tests/test_briefing*.py` **102 passed** (existing + 12 hidden).
- Real-issue tally after v404: **185/382**.

Artifacts: `data/cava_selfmaint_v404/results/`; session summary `tmp/unattended_v404_407.json` (stopped_reason `completed`, wall 419.0 s).
