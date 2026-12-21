# RESULT: Cava Agent self-maintenance gate v269 - 1/1 PASS

Status 2026-12-22: v269 **passed 1/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single
model edit replaced `parser.exit(2, ...)` with a stderr `sys.stderr.write` and
return 2 while also catching `SystemExit` and `OverflowError`; all 10 hidden
tests passed on the first attempt with no repair round. The real reference fix
is applied to the product. No capability claim follows.

- Base commit: `dee28784` (package commit `62d57e9b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, selector resolved `(314, 322)` 9 lines, targeted
  `tests/test_aisc_spec.py tests/test_aisc_date_order.py
  tests/test_aisc_date_validation.py` 37 passed).
- Selector: `--replace-region src/atomzero/aisc_spec.py:main:lines:314:322`
  (profile collection/write try/except block). Contract: `aisc_spec.main` must
  convert missing/unreadable or malformed profile JSON, invalid profile metrics
  (including huge integers that overflow `float`), and invalid
  `--generated-on` values into an `error: ...` message on stderr with return
  code 2 instead of raising `SystemExit` or `OverflowError`, while preserving
  valid `--check`/write/`--json` exit codes and output.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v269/hidden/test_t1.py` (missing/malformed profile,
  out-of-range metric, invalid date, huge-integer metric -> 2 with stderr
  error; check missing target/write+check/json/evidence shape/ISO date
  controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://hawk-advertisements-findlaw-std.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 106.5 s; wall 121.3 s (run summary 123.6 s); model calls 2,
  edit steps 1, `diff_lines: 16`, errors `[]`.
- Trace: baseline `5 passed, 5 failed`; plan; model raw replaced the except
  clause with `except (OSError, ValueError, SystemExit, OverflowError) as exc:
  import sys; sys.stderr.write(f"error: {exc}\n"); return 2`; edit passed and
  hidden was `10 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (catch `(OSError, ValueError, OverflowError)`
  and print `error: ...` to stderr returning 2 without catching unrelated
  SystemExit) applied to `src/atomzero/aisc_spec.py`; hidden tests placed in
  NEW separate file `tests/test_aisc_spec_main_errors.py`; targeted
  `tests/test_aisc_spec.py tests/test_aisc_date_order.py
  tests/test_aisc_date_validation.py tests/test_aisc_spec_main_errors.py`
  **47 passed** (10 hidden).
- Real-issue tally after v269: **118/247** (v268 117/246, v269 1/1 pass).

Artifacts: `data/cava_selfmaint_v269/results/`.
