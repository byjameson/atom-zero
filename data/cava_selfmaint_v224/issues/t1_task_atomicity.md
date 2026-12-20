# evaluation.archive_report coerces non-boolean ok flags

In `src/atomzero/evaluation.py`, `archive_report` uses `bool(item.get("ok"))`
and `bool(report.get("ok"))`, so non-boolean values are archived with wrong
success flags (`report["ok"]="false"` and `check["ok"]="false"` become `True`;
`1`, `0`, `[]`, `None` are also accepted).

`archive_report` must reject non-boolean `report.ok` and
`report.checks[i].ok` values with `ValueError` instead of `bool()` coercion,
while preserving boolean values, missing-field default `False`, derived
counts, timestamp/ID behavior, and content stripping.
