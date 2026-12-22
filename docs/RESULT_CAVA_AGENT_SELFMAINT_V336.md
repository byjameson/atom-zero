# RESULT: Cava Agent self-maintenance gate v336 - 1/1 PASS

Status 2026-12-23: v336 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `beacd24d` (package commit `367b06d0`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed, 8 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/scoreboard.py:record_run:lines:196:205`.
  Contract: task `scoreboard_record_run_timestamp_normalization`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v336/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates9` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 46.1 s; wall 67.2 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit normalized `_stamp(now)` with `.strip().replace('z','Z')`
  (diff_lines 13); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/scoreboard.py`; hidden
  tests placed in NEW separate file
  `tests/test_scoreboard_record_run_timestamp_normalization.py`.
- Targeted tests: `tests/test_scoreboard_load_jsonl.py tests/test_scoreboard.py
  tests/test_scoreboard_record_run_timestamp_normalization.py` **76 passed** (61
  prior + 15 hidden).
- Real-issue tally after v336: **155/314** (v335 154/313, v336 1/1 pass).

Artifacts: `data/cava_selfmaint_v336/results/`.
