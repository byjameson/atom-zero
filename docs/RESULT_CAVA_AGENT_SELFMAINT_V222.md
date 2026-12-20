# RESULT: Cava Agent self-maintenance gate v222 - 0/1

Status 2026-12-21: v222 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit replaced `_safe_relative_name` with a body adding a
`reserved_device_names` set but checking `part.upper() in
reserved_device_names` only on the full path component; names with extensions
(`con.txt`, `aux.log`, `sub/CON.txt`) still passed. Hidden tests improved from
baseline 3 passed / 10 failed to 9 passed / 4 failed (`diff_lines: 25`); the
repair round returned an identical body rejected by the no-op guard, leaving
final hidden 9 passed / 4 failed. The real reference fix is applied to the
product. No capability claim follows.

- Base commit: `9201f797` (package commit `4614548f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 10 failed / 3 passed,
  reference hidden 13 passed, selector resolved the 13-line function, targeted
  `tests/test_jobs.py` 27 passed before hidden append).
- Selector: `--replace src/atomzero/jobs.py:_safe_relative_name` (complete
  top-level function). Contract: `_safe_relative_name` must reject Windows
  reserved device names (`CON`, `PRN`, `AUX`, `NUL`, `COM1-9`, `LPT1-9`,
  case-insensitive, with extensions and in any path component) while
  preserving ordinary safe names, existing traversal/alias rejections,
  non-string rejection, and valid `JobSpec`/`JobReceipt` validation.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v222/hidden/test_t1.py` (8 reserved device names
  including `con.txt`, `aux.log`, `sub/CON.txt`; JobSpec input/output reserved
  rejection; JobReceipt reserved output rejection; controls for ordinary
  names like `console.txt`, `aux_file.txt`, `COM10`, existing unsafe/traversal
  names, non-strings, and valid JobSpec/JobReceipt).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 224.9 s; model calls 3, edit steps 2, `diff_lines: 25`;
  errors `["ValueError: no-op guard: returned body is identical to the current
  function; change the failing condition instead of copying it"]`.
- Trace: baseline `3 passed, 10 failed`; plan; first model raw 1,182 chars
  (module imports + `_safe_relative_name` with uppercase reserved set and
  `part.upper() in reserved_device_names`) applied but hidden remained
  `9 passed, 4 failed` (`con.txt`, `aux.log`, `sub/CON.txt`, JobReceipt
  `aux.log`); repair raw 1,200 chars repeated identical body, rejected
  no-op guard; final hidden `9 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (compute `stem = part.split(".", 1)[0].rstrip(
  " ").lower()`, reject if `stem in reserved`) is applied to
  `src/atomzero/jobs.py`; the 13 hidden tests are appended to
  `tests/test_jobs.py` (**40 passed**).
- Real-issue tally after v222: **104/200** (v221 104/199, v222 0/1).

Artifacts: `data/cava_selfmaint_v222/results/`.
