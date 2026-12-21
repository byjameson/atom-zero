# RESULT: Cava Agent self-maintenance gate v241 - 0/1

Status 2026-12-21: v241 failed **0/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. For the
`--replace-region ...:lines:146:160` selector both the first model output and
the repair round emitted 1,200 characters of repeated fenced python openers
with no replacement statements; both raised `ValueError: empty region block`,
hidden stayed at baseline 3 passed / 3 failed (`diff_lines: 0`). The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `25d3a517` (package commit `bada8a9d`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 3 passed,
  reference hidden 6 passed, selector resolved `(146, 160)` 15 lines, targeted
  `tests/test_doctor.py` 9 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/doctor.py:check_docs_index:lines:146:160` (DocMemory open/
  integrity try/except block). Contract: `doctor.check_docs_index` must
  validate an existing document index without creating tables or modifying
  file bytes, returning `fail` for empty, unrelated-SQLite or partial-schema
  files while preserving `ok`/`fail` behavior for valid indexes.
- Hidden tests: 6 collected tests in
  `data/cava_selfmaint_v241/hidden/test_t1.py` (empty existing file fails
  without init; unrelated SQLite fails without schema mutation; partial schema
  fails without adding tables/columns; controls for absent index ok/no create,
  valid index ok, orphan vector still fails).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://thinking-day-inline-head.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm).
- Wall time: task 297.1 s; wall 325.5 s; model calls 3, edit steps 2,
  `diff_lines: 0`; errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `3 passed, 3 failed`; plan; first raw 1,200 chars repeated
  fenced openers; edit raised empty region block; repair raw repeated fence
  noise; repair raised empty region block; final hidden `3 passed, 3 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (read-only `sqlite3` URI probe checking
  required tables `docs`, `doc_meta`, `doc_chunk_meta`, `doc_vectors` before
  opening `DocMemory`, returning `Check("docs-index","fail",...)` for invalid
  files) is applied to `src/atomzero/doctor.py`; the 6 hidden tests are
  appended to `tests/test_doctor.py` (**15 passed**).
- Real-issue tally after v241: **110/219** (v240 110/218, v241 0/1).

Artifacts: `data/cava_selfmaint_v241/results/`.
