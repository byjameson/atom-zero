# RESULT: Cava Agent self-maintenance gate v224 - 0/1

Status 2026-12-21: v224 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model edit correctly rejected non-boolean `ok` values but required
the field to be present (`report.get("ok")` / `item.get("ok")` with
`isinstance(..., bool)`), so a report or check missing `ok` raised instead of
defaulting to `False`; hidden improved from baseline 4 passed / 9 failed to
12 passed / 1 failed (`test_control_missing_ok_fields_default_to_false`,
`diff_lines: 36`). The repair round returned repeated fenced python blocks
and was rejected with `ValueError: no fenced block with the requested
function`; final hidden stayed 12 passed / 1 failed. The real reference fix
is applied to the product. No capability claim follows.

- Base commit: `affc41d9` (package commit `c3338d64`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 4 passed,
  reference hidden 13 passed, selector resolved the 42-line function, targeted
  `tests/test_evaluation.py` 20 passed before hidden append).
- Selector: `--replace src/atomzero/evaluation.py:archive_report` (complete
  top-level function). Contract: `archive_report` must reject non-boolean
  `report.ok` and `report.checks[i].ok` values with `ValueError` instead of
  `bool()` coercion, while preserving boolean values, missing-field default
  `False`, derived counts, timestamp/ID behavior, and content stripping.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v224/hidden/test_t1.py` (5 non-boolean report.ok params
  `["false", "true", 1, 0, None]`; 4 non-boolean check.ok params
  `["false", 1, 0, None]`; controls for valid booleans/counts/timestamp,
  missing ok fields default False, derived check counts, private output field
  stripping).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://seminars-les-bid-annotation.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 254.7 s; model calls 3, edit steps 2, `diff_lines: 36`;
  errors `["ValueError: no fenced block with the requested function"]`.
- Trace: baseline `4 passed, 9 failed`; plan; first model body used
  `ok_value = item.get("ok"); if not isinstance(ok_value, bool): raise`
  (no `False` default) -> hidden `12 passed, 1 failed` (missing-field default
  control); repair raw 1,200 chars of repeated fenced python openers rejected
  `no fenced block with the requested function`; final hidden `12 passed,
  1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`report_ok = report.get("ok", False)` and
  `check_ok = item.get("ok", False)` validated with `isinstance(..., bool)`,
  raising ValueError otherwise, and stored as `ok`) is applied to
  `src/atomzero/evaluation.py`; the 13 hidden tests are appended to
  `tests/test_evaluation.py` (**33 passed**).
- Real-issue tally after v224: **104/202** (v223 104/201, v224 0/1).

Artifacts: `data/cava_selfmaint_v224/results/`.
