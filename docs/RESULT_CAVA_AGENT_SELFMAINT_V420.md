# RESULT: Cava Agent self-maintenance gate v420 - 1/1 PASS

Status 2026-12-24: v420 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model added an early `if k <= 0: return []` guard to `ChatHuman.retrieve`; hidden tests passed.

- Base commit: `b4d70ce5` (package commit `44f77b33`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/chat_human.py:ChatHuman.retrieve:lines:458:458`.
  Contract: non-positive `k` must return `[]`; positive/default `k` ordering, duplicate suppression, closed-task exclusion and memory data stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v420/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates31` / `swift-matrix-03` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 103.7 s; wall 124.5 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/chat_human.py` (early non-positive k guard); hidden tests placed in
  new separate file `tests/test_chat_human_retrieve_nonpositive_k.py`.
- Targeted tests: `tests/test_chat_human*.py` **98 passed** (existing + 11 hidden).
- Real-issue tally after v420: **192/398**.

Artifacts: `data/cava_selfmaint_v420/results/`; session summary `tmp/unattended_v420_423.json` (stopped_reason `completed`, wall 488.3 s).
