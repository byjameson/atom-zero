# Test inventory and count reconciliation

Date: 2026-12-01

Test counts move when tests are added, removed, or when the VM has files that
are not in the repository. This note records the measured counts so a lower
number is not mistaken for lost coverage.

## Counts by release tag

Measured with `python -m pytest tests --collect-only -q` on the Windows host,
same environment, checked-out tag worktrees:

| tag | collected tests |
|---|---:|
| v3.0.0 | 1,807 |
| v3.1.0 | 1,810 |
| v3.2.0 | 1,826 |
| v3.3.0 | 1,826 |
| v3.4.0 | 1,841 |
| v3.5.0 | 1,856 |
| v3.6.0 | 1,859 |
| v3.7.0 | 1,859 |
| HEAD (2026-12-01) | **1,880** |

No release tag collected 2,000+ tests. The highest number in the release docs
was **1,885 passed** on the VM.

## Why 3.7.0 says 1,885 but the tag has 1,859

The VM test directory contained two test files that were **never in git**:

- `tests/test_teacher_mix.py`
- `tests/test_vastai_teacher.py`

They were the only remote-only files. With them the VM collected/passed
**1,885**; without them the repository tag is **1,859**, a difference of **26**
test cases. Later they referenced a removed `bundle.TEACHER_DATA` API and broke
collection, so they were deleted from the disposable VM only. No repository
test was removed.

## Current HEAD

- local host: **1,880 passed** (`pytest tests -q`)
- VM (after `scripts/vm_test.ps1 -Sync`): **1,880 passed** in 45.48 s
- benchmark: **20/20**

Net since v3.7.0: **+21** test cases, mostly corpus-v5 quality filters, v5
top-up accounting, v4 finalize/eval checks, gate-overlap auditing, Vast budget
guarding and teacher prompt-file support.

## Rule

Report **collected** and **passed** together, and sync the VM before counting.
A lower number means "fewer tests collected", not "coverage lost", unless a
git diff shows deleted tests.
