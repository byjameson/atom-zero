# RESULT: Cava Agent self-maintenance gate v213 - 0/1

Status 2026-12-20: v213 failed **0/1** in the bounded unattended session on
the same live fresh Colab T4 endpoint exposed through a Cloudflare quick
tunnel. For the `--replace-region ...:last_return` selector the model emitted
1,200 characters of repeated ```` ```python ```` fences with no usable
replacement statements; both the first edit and the repair round raised
`ValueError: empty region block`, hidden tests stayed at baseline 5 passed /
7 failed (`diff_lines: 0`). The real reference fix is applied to the product.
No capability claim follows.

- Base commit: `1fdf096a` (package commit `40a252fd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 7 failed / 5 passed,
  reference hidden 12 passed, selector resolved `(54, 54)` exact return line,
  targeted `tests/test_weekly_reports.py` 18 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/weekly_reports.py:WeeklyReportArchive._load:last_return`
  (line 54, `return [item for item in data if isinstance(item, dict)]`).
  Contract: `WeeklyReportArchive._load` must reject any non-object entry in
  the index list with `WeeklyReportError` (without modifying the file) while
  preserving valid object entries, BOM/object-shape tolerance, empty/missing
  index handling, and invalid-JSON rejection.
- Hidden tests: 12 collected tests in
  `data/cava_selfmaint_v213/hidden/test_t1.py` (6 parametrized bad list entries
  `["corrupt", 123, None, [], ["nested"], False]` asserting raise + file
  unchanged, 1 `{"reports": [...]}` bad entry, plus controls for valid
  object/list entries, BOM, invalid JSON, missing `reports` key, missing
  index file).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://banners-high-upper-receptor.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 277.7 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: empty region block", "ValueError: empty region
  block"]`.
- Trace: baseline `5 passed, 7 failed`; plan; first model raw was 1,200
  characters of repeated fenced python openers (no statements); edit raised
  `empty region block`; repair model returned the same fence-only output;
  repair raised `empty region block`; final hidden `5 passed, 7 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (reject any non-object index entry with
  `WeeklyReportError("weekly report entries must be JSON objects")`, return
  `data`) is applied to `src/atomzero/weekly_reports.py`; the 12 hidden tests
  are appended to `tests/test_weekly_reports.py` (**30 passed**).
- Real-issue tally after v213: **103/191** (v212 103/190, v213 0/1).

Artifacts: `data/cava_selfmaint_v213/results/`.
