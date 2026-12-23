# RESULT: Cava Agent self-maintenance gate v346 - 0/1 FAIL

Status 2026-12-23: v346 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The first model edit changed the target
region (14-line diff) but hidden tests stayed at baseline (3 passed / 6
failed); the repair attempt produced no change. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `2c888caf` (package commit `d1a3e837`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 3 passed;
  reference hidden 9 passed).
- Selector: `--replace-region src/atomzero/numeric_router.py:_durations:lines:37:39`.
  Contract: task `numeric_router_pure_hour_durations`.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v346/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates13` / `cosmic-wolf-f8` (RTX 4090, noble-fox-76),
  SSH-forwarded `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 89.1 s; wall 123.3 s; model calls 3, edit steps 2,
  `diff_lines: 14`, errors `['ValueError: edit produced no change']`.
- Trace: baseline 3 passed / 6 failed; first model edit left 3 passed / 6
  failed; repair returned identical region (`edit produced no change`); final
  hidden remained 3 passed / 6 failed.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/numeric_router.py`;
  hidden tests placed in NEW separate file
  `tests/test_numeric_router_pure_hour_durations.py`.
- Targeted tests: `tests/test_numeric_router.py
  tests/test_numeric_router_large_amount.py
  tests/test_numeric_router_pure_hour_durations.py` **39 passed**
  (30 prior + 9 hidden).
- Real-issue tally after v346: **157/324** (v345 157/323, v346 0/1 fail).

Artifacts: `data/cava_selfmaint_v346/results/`.
