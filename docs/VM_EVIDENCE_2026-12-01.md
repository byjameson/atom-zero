# VM evidence - 2026-12-01 (corpus v5 / finalize v4 tests)

Full suite on the Ubuntu 26.04 VMware VM (8 vCPU, CPU-only), after syncing
`src`, `tests`, `research`, `scripts` and `pyproject.toml`.

## Command

```powershell
powershell -NoProfile -File scripts/vm_test.ps1 -Sync
ssh byjameson@192.168.121.128 "cd ~/atom-zero && \
  PYTHONPATH=src .venv/bin/python -m pytest tests -q"
```

## Result

```text
1880 passed in 45.48s
summary: 20/20 checks passed
```

New tests included:

```text
tests/test_corpus_v5_filters.py    7 passed
tests/test_finalize_v4.py          2 passed
tests/test_topup_corpus_v5.py      4 passed
tests/test_audit_gate_overlap.py   3 passed
tests/test_budget_check.py         2 passed
18 passed in 0.12s
```

## Housekeeping

- `scripts/vm_test.ps1 -Sync` now also copies `scripts/`; tests under `tests/`
  import helpers from `scripts.vastai`.
- The VM had two test files that do not exist in the repository or in git
  history (`test_teacher_mix.py`, `test_vastai_teacher.py`). They referenced a
  removed `bundle.TEACHER_DATA` API and blocked collection. They were removed
  from the disposable VM only; nothing was deleted from the local repo or git.
- No repository tests or fixtures were removed.
