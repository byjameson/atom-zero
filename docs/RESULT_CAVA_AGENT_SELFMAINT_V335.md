# RESULT: Cava Agent self-maintenance gate v335 - 0/1 FAIL

Status 2026-12-23: v335 **failed 0/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit improved hidden tests to
9 passed / 6 failed but repair produced no change. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `beacd24d` (package commit `367b06d0`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 6 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/agent_runner.py:_repository_relative:lines:37:47`.
  Contract: task `agent_runner_windows_path_alias_validation`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v335/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates9` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 78.2 s; wall 99.3 s; model calls 3, edit steps 2,
  `diff_lines: 19`, errors `['ValueError: edit produced no change']`.
- Trace: model edit reached 9 passed / 6 failed (baseline 6 passed / 9 failed);
  repair produced no change.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/agent_runner.py`;
  hidden tests placed in NEW separate file
  `tests/test_agent_runner_windows_path_alias_validation.py`.
- Targeted tests: `tests/test_agent_runner.py tests/test_agent_bridge.py
  tests/test_agent_runner_windows_path_alias_validation.py` **90 passed** (75
  prior + 15 hidden).
- Real-issue tally after v335: **154/313** (v334 154/312, v335 0/1 fail).

Artifacts: `data/cava_selfmaint_v335/results/`.
