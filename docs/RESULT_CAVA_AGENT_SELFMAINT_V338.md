# RESULT: Cava Agent self-maintenance gate v338 - 0/1 FAIL

Status 2026-12-23: v338 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model emitted a region block with a
full function (rejected by shape guard); repair decreased return paths; hidden
tests stayed at baseline. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `fa48a818` (package commit `bc968fa2`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/consensus.py:_overlap:lines:53:57`.
  Contract: task `consensus_turkish_dotted_i_overlap`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v338/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates10` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 60.0 s; wall 79.3 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: region block must contain statements,
  not a full function/class', 'ValueError: shape check failed: return paths
  decreased (2 -> 1)']`.
- Trace: baseline 9 passed / 6 failed; both attempts rejected; final hidden
  remained 9 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/consensus.py`; hidden
  tests placed in NEW separate file
  `tests/test_consensus_turkish_dotted_i_overlap.py`.
- Targeted tests: `tests/test_consensus.py
  tests/test_consensus_turkish_dotted_i_overlap.py` **27 passed** (12 prior +
  15 hidden).
- Real-issue tally after v338: **155/316** (v337 155/315, v338 0/1 fail).

Artifacts: `data/cava_selfmaint_v338/results/`.
