# RESULT: Cava Agent self-maintenance gate v264 - 0/1

Status 2026-12-22: v264 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both the
first edit and the repair proposed replacing the selected region with a local
`try: aisc_path = resolve_aisc_path(...) except SystemExit ...` block; the
region shape guard rejected both with `ValueError: shape check failed: return
paths decreased (6 -> 4)`. Hidden stayed at baseline 6 passed / 4 failed with
`diff_lines: 0`. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `b58c7ce2` (package commit `98fd63d4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 6 passed,
  reference hidden 10 passed, selector resolved `(140, 158)` 19 lines, targeted
  `tests/test_audit.py` 6 passed).
- Selector: `--replace-region src/atomzero/audit.py:main:lines:140:158` (audit
  and coverage exception branches). Contract: `audit.main` must convert an
  invalid `--aisc-path` checkout into the standard stderr input error with
  return code 2 in both normal audit and `--coverage` modes (including `--json`)
  instead of letting `resolve_aisc_path`'s `SystemExit` escape, while preserving
  `resolve_aisc_path`'s own `SystemExit`, valid checkout discovery,
  runtime-error handling, summary exit codes and coverage reporting.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v264/hidden/test_t1.py` (normal/json/coverage/coverage+
  json invalid path returns 2, resolve_aisc_path SystemExit/valid locations/
  RuntimeError/summary success+failure/coverage controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 118.7 s; wall 134.4 s (run summary 136.4 s); model calls 3,
  edit steps 2, `diff_lines: 0`, errors `["ValueError: shape check failed:
  return paths decreased (6 -> 4)", "ValueError: shape check failed: return
  paths decreased (6 -> 4)"]`.
- Trace: baseline `6 passed, 4 failed`; plan; edit/repair both proposed local
  resolve_aisc_path try/except block, rejected by return-path shape guard;
  final `6 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (catch `(RuntimeError, SystemExit)` in both
  exception branches) applied to `src/atomzero/audit.py`; hidden tests placed
  in NEW separate file `tests/test_audit_invalid_aisc_path.py`; targeted
  `tests/test_audit.py tests/test_audit_invalid_aisc_path.py` **16 passed**
  (10 hidden).
- Real-issue tally after v264: **117/242** (v263 117/241, v264 0/1).

Artifacts: `data/cava_selfmaint_v264/results/`.
