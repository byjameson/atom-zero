# RESULT: Cava Agent self-maintenance gate v402 - 1/1 FAIL

Status 2026-12-23: v402 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit attempt was rejected with `ValueError: region block must contain statements, not a full function/class` and the second with `ValueError: lines region outside function _next_id: lines:81:87` (the pre-registered region included the method definition line); the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `dbc1a90f` (package commit `8aa7a0d8`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/knowledge_gaps.py:KnowledgeGapStore._next_id:lines:81:87`.
  Contract: `KnowledgeGapStore._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `add()` allocates the next id from valid `g<N>` entries; valid ids keep the existing 4-digit formatting behavior.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v402/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates26` / `brave-hawk-7a` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 66.4 s; wall 90.4 s; model calls 3, edit steps 2, errors `["ValueError: region block must contain statements, not a full function/class", "ValueError: lines region outside function _next_id: lines:81:87"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/knowledge_gaps.py` (`_next_id` skips ids whose int conversion raises ValueError); hidden tests placed in
  new separate file `tests/test_knowledge_gaps_next_id_oversized_stored_id.py`.
- Targeted tests: `tests/test_knowledge_gaps*.py`, `test_curiosity.py`, `test_curiosity_api.py`, `test_gap_loop.py` **76 passed** (existing + 13 hidden).
- Real-issue tally after v402: **184/380**.

Artifacts: `data/cava_selfmaint_v402/results/`; session summary `tmp/unattended_v400_403.json` (stopped_reason `too-many-failures`, wall 394.8 s).
