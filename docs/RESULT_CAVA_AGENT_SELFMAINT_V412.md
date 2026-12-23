# RESULT: Cava Agent self-maintenance gate v412 - 1/1 PASS

Status 2026-12-23: v412 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model resolved the default prefix with `prefix or root.resolve().name`, so syncing `.` uses the real directory name; hidden tests passed.

- Base commit: `a97832b9` (package commit `da780f29`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:DocMemory.sync_directory:lines:1071:1071`.
  Contract: syncing a relative directory such as `.` must resolve a non-empty default prefix from the real directory name; explicit prefix override, recursive/prune behavior, absolute paths and invalid path errors stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v412/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates29` / `noble-orbit-0f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 96.8 s; wall 122.7 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py` (`sync_directory` falls back through `root.name or root.resolve().name or "documents"`); hidden tests placed in
  new separate file `tests/test_doc_memory_sync_directory_dot_empty_prefix.py`.
- Targeted tests: `tests/test_doc_memory*.py`, `test_jepa_doc_memory.py` **115 passed** (existing + 11 hidden).
- Real-issue tally after v412: **189/390**.

Artifacts: `data/cava_selfmaint_v412/results/`; session summary `tmp/unattended_v412_415.json` (stopped_reason `completed`, wall 489.5 s).
