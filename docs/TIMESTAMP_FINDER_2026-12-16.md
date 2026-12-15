# Timestamp/timezone finder branch (2026-12-16)

A new deterministic candidate finder for **date/time handling** defects
(`research/timestamp_finder.py`), opened after the atomicity finder reached
zero candidates on `src/atomzero` (v65/v66).

## Patterns

- `naive-now-without-tz`: an optional `now` parameter defaulted with
  `now = now or datetime.now(...)` but never normalized (`tzinfo` /
  `astimezone` absent). Motivated by gate v13.
- `lexical-timestamp-sort`: `sorted(..., key=lambda ...)` compares raw
  timestamp fields (`at`, `created`, ...) without parsing. Motivated by v17.
- `raw-datetime-stamp`: `stamp = now or time.strftime(...)` can leak a
  `datetime` object into a string/JSON field. Motivated by v21/v22.
- `ignored-now-anchor`: a function accepts `now` but computes a wall-clock
  offset with `datetime.now()`/`time.time()` in a subtraction outside a
  `now`-guarded fallback or exception handler. Motivated by v20.
- `strip-tzinfo-without-conversion`: `.replace(tzinfo=None)` without
  `.astimezone()` on the same receiver.
- `naive-aware-compare`: an ISO-parsed value (`fromisoformat`) compared
  against `datetime.fromtimestamp` without timezone normalization.
- `strict-iso-strptime`: `datetime.strptime(..., "%Y-%m-%dT%H:%M:%S")`
  rejects valid trailing `Z`, offset and fractional ISO timestamps.

## Benchmark

Manifest: `data/timestamp_bench/manifest.json` (5 known fixed v13/v17/v20/v21/v22
defects; each case points at its pre-fix commit).

```
recall 5/5 = 100.00% | precision 5/13 = 38.46% | effective precision 8/13 = 61.54%
```

Flagged sites include other real/open timestamp defects in the same pre-fix
files (for example `_task_recent` and `_source_recent` in `briefing.py`), so
strict precision understates usefulness; `effective precision` only counts
manifest function names.

## Current open candidates on `src/atomzero` (5)

```
briefing.py:1174 _task_recent [strip-tzinfo-without-conversion]
briefing.py:1186 _source_recent [naive-aware-compare]
briefing.py:1211 build_weekly_review [strip-tzinfo-without-conversion]
priority.py:56  _age_days [strict-iso-strptime]
timeline.py:95  extract_timeline [lexical-timestamp-sort]
```

The `timeline.py` flag is a candidate only: timeline dates are normally
normalized day/year strings, so human review may classify it as benign.

## Limits

- Candidate generator only; human review, prereg, hidden tests and gate runs
  are still required. It is syntactic and can miss data-flow bugs or flag
  acceptable local-format sorts.
- No release, capability, autonomy/ASI or RSI claim follows.
