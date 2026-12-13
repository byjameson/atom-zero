# v42 multi-line teacher-data plan

Status: tasks and verification are frozen locally. No GPU run, no
Kaggle/Colab job, no adapter training, no commit. Terminal-Bench is
not read or used.

## Teacher tasks

- tasks: 12
- task bundle SHA-256: `cbb91a3ed413f537255c15ce7a3a9d2673cd4337ef2e7cb4193b57b84a5f477e`
- verification: `data/terminal_tool_v42/verification.json`, all_ok=true
- each fix adds at least two lines or one multi-line construct

| task | added lines | buggy pytest | fixed pytest |
|---|---:|---|---|
| `balanced_brackets` | 9 | `1 failed, 3 passed in 0.16s` (exit 1) | `4 passed in 0.03s` (exit 0) |
| `binary_search_index` | 11 | `1 failed, 3 passed in 0.11s` (exit 1) | `4 passed in 0.03s` (exit 0) |
| `chunk_by_size` | 4 | `2 failed, 1 passed in 0.11s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `compress_ranges` | 14 | `2 failed, 2 passed in 0.19s` (exit 1) | `4 passed in 0.03s` (exit 0) |
| `dedupe_adjacent` | 5 | `2 failed, 1 passed in 0.17s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `factorize` | 10 | `2 failed, 1 passed in 0.10s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `flatten_nested` | 7 | `2 failed, 1 passed in 0.16s` (exit 1) | `3 passed in 0.04s` (exit 0) |
| `group_by_parity` | 5 | `1 failed, 2 passed in 0.15s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `insert_sorted` | 6 | `1 failed, 2 passed in 0.10s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `longest_run` | 11 | `2 failed, 1 passed in 0.15s` (exit 1) | `3 passed in 0.03s` (exit 0) |
| `merge_sorted` | 12 | `1 failed, 2 passed in 0.16s` (exit 1) | `3 passed in 0.04s` (exit 0) |
| `run_length_encode` | 14 | `1 failed, 2 passed in 0.18s` (exit 1) | `3 passed in 0.03s` (exit 0) |

Every task ships `buggy.py`, `test_buggy.py` and `fixed.py`. The
buggy bodies are one-line wrong algorithms; the fixed bodies require
loops, conditionals, recursion or accumulators.

## Model plan for the teacher kernel

- primary: `Qwen/Qwen2.5-Coder-14B-Instruct-AWQ` in 4-bit AWQ on a
  Kaggle Tesla T4 (about 9 GB of weights; 15.6 GB available)
- fallback: `Qwen/Qwen2.5-Coder-7B-Instruct` in 4-bit nf4 if the AWQ
  backend, download or memory load fails
- forced setup observations: `cat buggy.py`, `cat test_buggy.py`
- one fenced bash command per turn, 8 turns, 30 second timeout,
  hidden pytest after every turn
- kernel metadata enables GPU and internet; no dataset dependency

No Kaggle push or GPU run is performed in this preparation step.

## Kernel source

- `kaggle/terminal_v42_teacher/teacher.py`
- size: 33,788 bytes
- source SHA-256: `cb6d5a9eb1534391e72ba51d5fbfcae71e5205aa213b804dfadbb64aa2a1a051`
- embedded task bundle SHA-256: `54ee502a5cbfe08437aaf5b613badb472ea76b08403098595875cbffdead0399`
- kernel id: `gkhanava/atom-zero-v42-teacher-14b-awq`
- primary model: `Qwen/Qwen2.5-Coder-14B-Instruct-AWQ`, 4-bit AWQ
- fallback model: `Qwen/Qwen2.5-Coder-7B-Instruct`, 4-bit nf4
- forced seeds: `cat buggy.py`, `cat test_buggy.py`
- limits: 8 turns, 30 second timeout, hidden pytest
- GPU and internet enabled; no dataset sources

Not pushed or run. Do not push or run until explicitly scheduled.
