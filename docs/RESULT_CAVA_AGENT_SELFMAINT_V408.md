# RESULT: Cava Agent self-maintenance gate v408 - 1/1 PASS

Status 2026-12-23: v408 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model added `OverflowError` to the `except` tuple around `int(max_sentences)`, matching the contract.

- Base commit: `f5163c74` (package commit `a82195ee`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:extractive_summary:lines:468:471`.
  Contract: non-finite `max_sentences` (inf/-inf) must fall back to the default 5 (clamped 1..20) like TypeError/ValueError; valid ints/coercions, dedup, truncation and empty-chunk behavior stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v408/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates28` / `calm-comet-27` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 77.7 s; wall 111.3 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: same reference fix applied to `src/atomzero/doc_memory.py` (`extractive_summary` catches `OverflowError`); hidden tests placed in
  new separate file `tests/test_doc_memory_extractive_summary_nonfinite_max_sentences.py`.
- Targeted tests: `tests/test_doc_memory*.py`, `test_jepa_doc_memory.py` **104 passed** (existing + 11 hidden).
- Real-issue tally after v408: **187/386**.

Artifacts: `data/cava_selfmaint_v408/results/`; session summary `tmp/unattended_v408_411.json` (stopped_reason `completed`, wall 477.3 s).
