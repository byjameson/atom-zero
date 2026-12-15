# Timestamp/timezone finder branch (2026-12-16)

A new deterministic candidate finder for **date/time handling** defects
(`research/timestamp_finder.py`), opened after the atomicity finder reached
zero candidates on `src/atomzero` (v65/v66).

## Patterns

- `naive-now-without-tz`: an optional `now` parameter defaulted with
  `now = now or datetime.now(...)` but never normalized (`tzinfo` /
  `astimezone` absent). Motivated by gate v13.
- `lexical-timestamp-sort`: `sorted(..., key=...)` / `.sort(key=...)`
  compares raw timestamp fields (`at`, `created`, `exported_at`, `valid_from`,
  ...) without parsing. Extended to cover `str(...)`-wrapped and
  `.get("valid_from", "")`-style sort keys and local named key functions.
  Motivated by v17 and v74 and the open weekly-report sorts.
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
  rejects valid trailing `Z`, offset and fractional ISO timestamps. Extended
  to `time.strptime(...)` (e.g. `research_queue.recover_stale_running`).
- `lexical-timestamp-compare`: ordering comparison (`<`, `<=`, `>`, `>=`)
  against raw timestamp fields (e.g. `if event["at"] > last_at`,
  `record.get("at", "") > best`) rather than parsed instants. Date-only
  `due`/`date` comparisons are excluded. Motivated by v72/v73.
- `aware-date-without-conversion`: local calendar-date extraction with
  `now.date()`, `datetime.fromisoformat(...).date()`, or
  `date.fromisoformat(text[:10])` / sliced variable without
  `astimezone()`/`_as_local` normalization. Motivated by the open
  `freshness._resolve_now` and `briefing._today_from_now` defects.
- `literal-z-without-utc`: formatting a datetime with a literal trailing `Z`
  (`now.strftime("%Y-%m-%dT%H:%M:%SZ")`) without converting aware values using
  `astimezone()`/UTC-anchored receivers. Motivated by gate v71.

## Benchmark

Manifest: `data/timestamp_bench/manifest.json` (14 cases at pre-fix
commits):

- 5 bugs fixed by earlier gates v13/v17/v20/v21/v22 (original held-out cases).
- 4 preregistered gate pre-fix targets v71-v74 at base `a02320d4`
  (`adapter_candidates.promote_candidate`, `escalation.summarize_growth`,
  `improvement.summarize_ledger`, `priority.rank_tasks`).
- 5 open audit candidates at `a02320d4` exercising the new/extended rules:
  `research_queue.recover_stale_running`,
  `weekly_reports.list`, `weekly_reports._keep_split`,
  `freshness._resolve_now`, `briefing._today_from_now`.

```
recall 14/14 = 100.00% | precision 14/31 = 45.16% | effective precision 23/31 = 74.19%
```

The original five fixed cases still have recall 5/5 under the extended
finder. On the old five-case manifest alone, extended rules increased flagged
candidates from 13 to 16 (precision 5/16 = 31.25%, effective precision
8/16 = 50.00% vs the pre-extension 5/13 and 8/13): the new rules also flag
other real/open timestamp defects in the same pre-fix files (for example
`priority._age_days` / `rank_tasks` and `briefing._today_from_now`), not
just the manifest target functions. Strict precision therefore understates
usefulness; `effective precision` only counts manifest function names.

## Current open candidates on `src/atomzero` (18 flags)

```
adapter_candidates.py:926 promote_candidate [literal-z-without-utc]
aisc_spec.py:124 _default_generated_on [aware-date-without-conversion]
briefing.py:68 _today_from_now [aware-date-without-conversion]
briefing.py:1174 _task_recent [strip-tzinfo-without-conversion]
briefing.py:1186 _source_recent [naive-aware-compare]
briefing.py:1211 build_weekly_review [strip-tzinfo-without-conversion]
conversation_memory.py:477 ConversationMemory._neural_rerank [lexical-timestamp-sort]
conversation_memory.py:496 ConversationMemory._hybrid_rerank [lexical-timestamp-sort]
escalation.py:479 summarize_growth [lexical-timestamp-compare]
freshness.py:39 _resolve_now [aware-date-without-conversion]
improvement.py:853 summarize_ledger [lexical-timestamp-compare]
priority.py:56 _age_days [strict-iso-strptime]
priority.py:137 rank_tasks [lexical-timestamp-sort]
research_queue.py:223 ResearchQueue.recover_stale_running [strict-iso-strptime]
temporal.py:40 parse_date [aware-date-without-conversion]
timeline.py:95 extract_timeline [lexical-timestamp-sort]
weekly_reports.py:186 WeeklyReportArchive.list [lexical-timestamp-sort]
weekly_reports.py:214 WeeklyReportArchive._keep_split [lexical-timestamp-sort]
```

Some are candidates only and need human review. `timeline.py` dates are
normally normalized day/year strings; `aisc_spec._default_generated_on`
slices a `created` prefix that may already be date-only; `temporal.parse_date`
extracts `.date()` for validity windows; the `conversation_memory` rerank
sorts compare raw `valid_from` strings. `weekly_reports` named-key and lambda
sorts remain open after v74 targeted only `priority.rank_tasks`.

## Limits

- Candidate generator only; human review, prereg, hidden tests and gate runs
  are still required. It is syntactic and can miss data-flow bugs or flag
  acceptable local-format sorts/date strings.
- No release, capability, autonomy/ASI or RSI claim follows.
