# RESULT: Cava Agent self-maintenance gate v270 - 0/1

Status 2026-12-22: v270 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first edit
returned empty fence noise rejected as `ValueError: empty region block`; the
first repair replaced a broad 59-line region with a wrong-semantics handler
(returning runner_failed for missing result and dropping existing result block
keys), regressing hidden from baseline 6 passed / 4 failed to 4 passed /
6 failed; the second repair returned empty fence noise rejected again; final
hidden stayed 4 passed / 6 failed. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `dee28784` (package commit `62d57e9b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 6 passed,
  reference hidden 10 passed, selector resolved `(292, 299)` 8 lines, targeted
  `tests/test_self_improve.py` 41 passed).
- Selector: `--replace-region
  src/atomzero/self_improve.py:_run_adapter_curriculum:lines:292:299`
  (result read try/except block). Contract: `_run_adapter_curriculum` must
  treat a curriculum result JSON file that cannot be decoded as UTF-8 (UTF-16
  bytes or invalid UTF-8 bytes) as an unreadable result (`status="error"`,
  `reasons=["result_unreadable"]`, `error="curriculum result JSON could not be
  read"`) without leaking `UnicodeDecodeError`, while preserving
  missing-result, invalid-JSON, non-object JSON, failed-command,
  threshold-floor and valid-pass behavior.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v270/hidden/test_t1.py` (UTF-16 bytes, invalid UTF-8
  tail, UTF-16 valid JSON, run_loop mode all result_unreadable; missing/invalid/
  non-object/valid-pass/failed-command/threshold-floor controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://hawk-advertisements-findlaw-std.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 377.5 s; wall 395.3 s (run summary 397.1 s); model calls 4,
  edit steps 2, `diff_lines: 59`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `6 passed, 4 failed`; plan; edit empty fences rejected;
  repair applied wrong broad handler -> `4 passed / 6 failed`; next repair
  empty fences rejected; final `4 passed / 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`except (OSError, UnicodeError)` for
  result_unreadable) applied to `src/atomzero/self_improve.py`; hidden tests
  placed in NEW separate file `tests/test_self_improve_result_encoding.py`;
  targeted `tests/test_self_improve.py tests/test_self_improve_result_encoding.py`
  **51 passed** (10 hidden).
- Real-issue tally after v270: **118/248** (v269 118/247, v270 0/1).

Artifacts: `data/cava_selfmaint_v270/results/`.
