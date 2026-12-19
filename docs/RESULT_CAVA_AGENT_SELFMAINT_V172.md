# RESULT: Cava Agent self-maintenance gate v172 - 0/1

Status 2026-12-19: v172 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`, HF token injected in the server cell). The model restructured the loop
without changing the key predicate; the task is consumed. No capability claim
follows.

- Base commit: `e25a8281`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector: `--replace src/atomzero/defect_scan.py:duplicate_dict_keys`.
- Hidden test: 3 tests in `data/cava_selfmaint_v172/hidden/test_t1.py` (a
  negative duplicate key, a `None` duplicate key, and computed/unique keys
  staying clean).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://felt-overhead-have-geography.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 128.9 s; model calls 3, edit steps 2, `diff_lines: 37`.
- Trace: baseline `2 failed, 1 passed`. The first edit rewrote the loop
  structure but kept `_dict_key_value` and `if value is None: continue`, so
  the hidden suite stayed at `2 failed, 1 passed`; the repair returned the
  same body and was rejected with `ValueError: no-op guard: returned body is
  identical to the current function`.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: the reference fix (local key predicate that
  handles `ast.UnaryOp` negative numeric constants and uses a unique missing
  sentinel so a `None` key is kept) is applied to `src/atomzero/defect_scan.py`
  with three regression tests in `tests/test_defect_scan.py` (16 passed).
- Real-issue tally after v172: **88/150** (v171 88/149, v172 0/1).

Artifacts: `data/cava_selfmaint_v172/results/`.
