# defect_scan._group_reads multi-argument group calls

In `src/atomzero/defect_scan.py`, `_group_reads()` only accepts one positional argument, so `match.group(1, 2)` (which reads group 2) is ignored and `regex_group_overreads()` misses real overreads on 1-group patterns.

All constant integer positional arguments of `group()` calls must contribute to the highest read index so multi-arg overreads are reported; clean patterns, zero/negative reads, non-constant arguments, unrelated calls and compile-error behavior stay unchanged.
