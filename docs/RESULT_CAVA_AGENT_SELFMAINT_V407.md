# RESULT: Cava Agent self-maintenance gate v407 - 1/1 PASS

Status 2026-12-23: v407 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model wrapped the `int()` conversion in try/except and added a 4300-digit guard; hidden tests passed.

- Base commit: `f0edd412` (package commit `65905179`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/research_queue.py:ResearchQueue._next_id:lines:129:134`.
  Contract: `ResearchQueue._next_id()` must ignore numeric ids whose digits overflow/are unusable just like other non-matching ids, so `add()` allocates the next id from valid `r<N>` entries; valid ids keep the existing 4-digit formatting behavior.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v407/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates27` / `golden-orbit-b0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 64.9 s; wall 94.6 s; model calls 2, edit steps 1, errors `[]`, diff_lines 18.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/research_queue.py` (`_next_id` skips ids whose int conversion raises ValueError); hidden tests placed in
  new separate file `tests/test_research_queue_next_id_oversized_stored_id.py`.
- Targeted tests: `tests/test_research_queue*.py`, `test_research_worker.py`, `test_real_issue_regressions.py` **218 passed** (existing + 13 hidden).
- Real-issue tally after v407: **186/385**.

Artifacts: `data/cava_selfmaint_v407/results/`; session summary `tmp/unattended_v404_407.json` (stopped_reason `completed`, wall 419.0 s).
