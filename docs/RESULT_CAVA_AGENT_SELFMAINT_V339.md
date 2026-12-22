# RESULT: Cava Agent self-maintenance gate v339 - 0/1 FAIL

Status 2026-12-23: v339 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). Both model/repair attempts returned
empty fenced blocks with no edit applied; hidden tests stayed at baseline. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `fa48a818` (package commit `bc968fa2`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed, 8 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/expert_router.py:_score:lines:45:53`.
  Contract: task `expert_router_marker_word_boundaries`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v339/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates10` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 82.8 s; wall 105.9 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `['ValueError: empty region block',
  'ValueError: empty region block']`.
- Trace: baseline 8 passed / 7 failed; both model and repair returned empty
  fence markers; final hidden remained 8 passed / 7 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/expert_router.py`;
  hidden tests placed in NEW separate file
  `tests/test_expert_router_marker_word_boundaries.py`.
- Targeted tests: `tests/test_expert_router.py
  tests/test_expert_router_marker_word_boundaries.py` **37 passed** (22 prior
  + 15 hidden).
- Real-issue tally after v339: **155/317** (v338 155/316, v339 0/1 fail).

Artifacts: `data/cava_selfmaint_v339/results/`.
