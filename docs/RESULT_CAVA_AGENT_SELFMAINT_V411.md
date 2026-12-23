# RESULT: Cava Agent self-maintenance gate v411 - 1/1 PASS

Status 2026-12-23: v411 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model added `ValueError` to the `except` tuple around `json.loads`, matching the contract.

- Base commit: `f5163c74` (package commit `a82195ee`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/knowledge_gaps.py:KnowledgeGapStore._load:lines:52:56`.
  Contract: persisted index JSON whose parse raises plain ValueError (oversized integer literal) must raise `KnowledgeGapError('cannot read knowledge gaps: ...')`; valid files, missing defaults and schema checks stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v411/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates28` / `calm-comet-27` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 80.3 s; wall 124.4 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: same reference fix applied to `src/atomzero/knowledge_gaps.py` (`KnowledgeGapStore._load` catches `(OSError, ValueError)`); hidden tests placed in
  new separate file `tests/test_knowledge_gaps_load_oversized_int_json.py`.
- Targeted tests: `tests/test_knowledge_gaps*.py`, `test_curiosity.py`, `test_curiosity_api.py`, `test_gap_loop.py` **87 passed** (existing + 11 hidden).
- Real-issue tally after v411: **188/389**.

Artifacts: `data/cava_selfmaint_v411/results/`; session summary `tmp/unattended_v408_411.json` (stopped_reason `completed`, wall 477.3 s).
