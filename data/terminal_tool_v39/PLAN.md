# v39 data-preparation plan

Status: tasks and validation are frozen locally. No Kaggle run, no GPU
training, no adapter, no canonical registry or release change.
Terminal-Bench is not read or used.

## Teacher task corpus

- tasks: 16
- task bundle SHA-256: `fba9e8c682445c981a09f3c97220123c8d5a91f9665a21668efd68db1e94a280`
- verification: `data/terminal_tool_v39/verification.json`, all_ok=true

| task | buggy pytest | fixed pytest |
|---|---|---|
| `abs_diff` | `1 failed, 2 passed in 0.22s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `bool_to_int` | `2 failed, 1 passed in 0.16s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `capitalize_first` | `2 failed, 1 passed in 0.21s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `count_above` | `2 failed, 1 passed in 0.19s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `drop_last` | `2 failed, 1 passed in 0.22s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `find_index` | `2 failed, 1 passed in 0.12s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `first_char` | `1 failed, 2 passed in 0.19s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `is_even` | `3 failed in 0.14s` (exit 1) | `3 passed in 0.04s` (exit 0) |
| `join_words` | `1 failed, 2 passed in 0.13s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `max_of_three` | `1 failed, 2 passed in 0.18s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `mean_ints` | `2 failed, 1 passed in 0.11s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `min_max_diff` | `3 failed in 0.19s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `remove_spaces` | `1 failed, 2 passed in 0.20s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `sign_text` | `1 failed, 2 passed in 0.18s` (exit 1) | `3 passed in 0.02s` (exit 0) |
| `swap_case` | `1 failed, 2 passed in 0.16s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `double_values` | `3 failed in 0.21s` (exit 1) | `3 passed in 0.03s` (exit 0) |

Each task ships `buggy.py`, `test_buggy.py` and `fixed.py`. Every
buggy source fails at least one test and every fixed source passes
all tests locally.

## Frozen validation

- rows: 4
- validation JSONL SHA-256: `a181eae83b05d4f064750c0a0c15d086537841cce5c45c9c51bd41226a268dfd`
- validation bundle SHA-256: `5304f12d65e15e5102016bf65e2411b4667852742d5c973b24092cbb3b1c59f5`

| task | kind | probe / success | local verification |
|---|---|---|---|
| `median_of_three` | code | pytest | buggy `2 failed, 1 passed in 0.16s`; fixed `3 passed in 0.02s` |
| `product_of_list` | code | pytest | buggy `2 failed, 1 passed in 0.20s`; fixed `3 passed in 0.02s` |
| `git-commit-count` | shell | `git rev-list --count HEAD` | exit 0, output `3 / warning: in the working copy of 'events.txt', LF will be replaced by CRLF the next time Git touches it / warning: in the working copy of 'events.txt', LF will be replaced by CRLF the next time Git touches it / warning: in the working copy of 'events.txt', LF will be replaced by CRLF the next time Git touches it` |
| `newest-file` | shell | `find . -maxdepth 1 -type f ! -name 'setup.sh' -printf '%T@ %f\n' | sort -nr | head -n 1 | cut -d' ' -f2-` | exit 0, output `newest.txt` |

The shell probes were executed with Git Bash on the local host; the
outputs matched the frozen expectations.

## Kernel source

- `kaggle/terminal_v39_teacher/teacher.py`
- size: 30,094 bytes
- source SHA-256: `1f70d8e2ab8fdf64c37c21d2185d0f4379fff501f5c1e15f3a36911ef2edea47`
- embedded task bundle SHA-256: `752ba21e05b0f12be1b5c751939b0228f2912185f73040ede7f905b3d7d58f5c`
- kernel id: `gkhanava/atom-zero-v39-teacher-7b-inspect`
- model: `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4
- seeds: `cat buggy.py`, `cat test_buggy.py`
- limits: 8 turns, 30 second command timeout, hidden pytest

Not pushed or run. Do not push or run until explicitly scheduled.
