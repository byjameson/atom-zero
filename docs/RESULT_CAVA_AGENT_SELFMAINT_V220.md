# RESULT: Cava Agent self-maintenance gate v220 - 0/1

Status 2026-12-20/21: v220 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The model returned complete `_stamp` bodies that rejected invalid inputs
correctly (all 9 defect tests fixed) but changed valid timestamp formatting:
the first edits converted valid ISO strings (including offsets like `+02:00`)
to UTC `Z` strings, failing the control
`test_control_valid_datetime_and_iso_strings_unchanged` (11 passed / 1 failed);
the final repair returned `dt.isoformat()`, also failing the valid-string
format and `None`/record controls (10 passed / 2 failed, `diff_lines: 45`).
The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `c6d63c3f` (package commit `c4b090fe`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 3 passed,
  reference hidden 12 passed, selector resolved the 7-line function, targeted
  `tests/test_scoreboard.py` 40 passed before hidden append).
- Selector: `--replace src/atomzero/scoreboard.py:_stamp` (complete top-level
  function). Contract: `_stamp` must accept only `None`, `datetime` (naive
  treated as UTC), and valid ISO-8601 strings, raising `ValueError` for all
  other values/falsy non-timestamps/invalid ISO strings without appending to
  `runs`, while preserving valid timestamp formatting and existing record
  validation.
- Hidden tests: 12 collected tests in
  `data/cava_selfmaint_v220/hidden/test_t1.py` (7 invalid/falsy values
  `[123, 0, True, "", "yesterday", [], "2026-13-40T00:00:00Z"]` asserting
  ValueError; 2 `record_run` bad-now rejections without appending; controls
  for valid datetime/ISO strings unchanged including `+02:00` and date-only,
  `None` and valid `record_run`/`verify_runs`, invalid commit/count rejection).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://deadline-taught-patrick-efforts.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 244.5 s; model calls 4, edit steps 1, `diff_lines: 45`,
  `errors: []`.
- Trace: baseline `3 passed, 9 failed`; plan; first model body validated
  inputs but normalized valid ISO strings to UTC `Z` -> hidden `11 passed, 1
  failed` (valid formatting control); repair 1 same failure (`11 passed, 1
  failed`); repair 2 used `dt.isoformat()` -> hidden `10 passed, 2 failed`
  (valid formatting + None/record controls); final hidden `10 passed, 2
  failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (return `now` unchanged for stripped non-empty
  strings validated with `datetime.fromisoformat` after `Z/z` -> `+00:00`
  substitution; raise ValueError otherwise) is applied to
  `src/atomzero/scoreboard.py`; the 12 hidden tests are appended to
  `tests/test_scoreboard.py` (**52 passed**).
- Real-issue tally after v220: **104/198** (v219 104/197, v220 0/1).

Artifacts: `data/cava_selfmaint_v220/results/`.
