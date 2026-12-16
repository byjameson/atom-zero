# RESULT: Cava Agent self-maintenance gate v78 - 0/1

Status 2026-12-16: v78 failed **0/1** in the VPS-relayed bounded unattended
session (v78-v83; `threshold 0`, `max-failures 2`). Model failure; task
consumed, not reusable. No capability claim follows.

- Base commit: `ef4a9245`; `gate_loop --validate` reported `verdict: ok` before
  the run (base_passed false, reference_passed true).
- Selector: `find:key=lambda item: str(item.get("exported_at"` resolved to the
  `sorted(...)` key in `WeeklyReportArchive._keep_split`
  (`src/atomzero/weekly_reports.py`).
- Hidden test: human-authored from the timestamp finder candidate
  (`weekly_reports.py:214 WeeklyReportArchive._keep_split
  [lexical-timestamp-sort]`).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4 fresh server at `f30bb123`:
  prompt cap 3072 tokens, max new 1024, generation lock), `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 116.0 s, gate 121.8 s; model calls 3 (plan + edit + repair),
  edit steps 2, errors `["ValueError: region block must contain statements,
  not a full function/class"]`, `diff_lines: 20`.
- Failure mode: first edit applied (`datetime.fromisoformat` + UTC +
  `reverse=True`) but did not map invalid/missing `exported_at`; hidden test 1
  failed, test 2 raised `ValueError: Invalid isoformat string: 'not-a-date'`.
  The repair round returned a `def parse_exported_at(item)` helper before the
  `ordered = sorted(...)` statement; the region validator rejected the block
  as a full function/class definition, so the repair Fixed region stayed at the
  first edit and hidden result was 1 failed / 1 passed.
- Decision: record **0/1**; do not reuse this task.
- Human-reviewed product fix: reference fix applied to
  `src/atomzero/weekly_reports.py` (`_keep_split` parses each report's
  `exported_at` as UTC instant with Z/z normalization, naive-as-UTC,
  invalid/missing `-inf`, keeping newest first; `(kept, removed)` shape
  preserved) with regression test
  `test_keep_split_orders_by_utc_instant_and_handles_invalid` in
  `tests/test_real_issue_regressions.py`. Not a gate pass.
- Real-issue tally after v78: **37/56**.

Artifacts: `data/cava_selfmaint_v78/results/`.
