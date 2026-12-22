# RESULT: Cava Agent self-maintenance gate v317 - 0/1 FAIL

Status 2026-12-22: v317 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit broke the store access
path; repair produced no change. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `9c6a4233` (package commit `9ad593db`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed, 7 passed;
  reference hidden 12 passed).
- Selector: `--replace-region src/atomzero/knowledge_gaps.py:KnowledgeGapStore.stats:lines:145:149`.
  Contract: task `knowledge_gaps_stats_status_total_collision`.
- Hidden tests: 12 collected tests in
  `data/cava_selfmaint_v317/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates3` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 65.6 s; wall 95.7 s; model calls 3, edit steps 2,
  `diff_lines: 20`, errors `['ValueError: edit produced no change']`.
- Trace: model edit replaced `self.list()` counting with direct `self.gaps`
  access and skipped status `"total"` (diff_lines 20), but the final hidden run
  was 0 passed / 12 failed (baseline 7 passed / 5 failed); repair edit produced
  no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_gaps.py`
  (keep aggregate total equal to stored count and prevent status expansion
  from overwriting `total`); hidden tests placed in NEW separate file
  `tests/test_knowledge_gaps_stats_status_total_collision.py`.
- Targeted tests: `tests/test_knowledge_gaps.py tests/test_bom_json_stores.py
  tests/test_knowledge_gaps_stats_status_total_collision.py` **37 passed**
  (25 prior + 12 hidden).
- Real-issue tally after v317: **146/295** (v316 146/294, v317 0/1 fail).

Artifacts: `data/cava_selfmaint_v317/results/`.
