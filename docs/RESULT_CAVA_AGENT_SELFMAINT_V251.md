# RESULT: Cava Agent self-maintenance gate v251 - 0/1

Status 2026-12-21: v251 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
edit replaced the expanded region with a `block = "\n".join(...)` statement
using `raw.splitlines(keepends=True)` that broke `split_blocks`; hidden went
from baseline 3 passed / 4 failed to 0 passed / 7 failed, and both repair
rounds repeated the same body with no improvement. The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `e2a765dd` (package commit `44e8fc98`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 3 passed,
  reference hidden 7 passed, selector resolved `(38, 38)` 1 line, targeted
  `tests/test_version_diff.py` 17 passed).
- Selector: `--replace-region
  src/atomzero/version_diff.py:split_blocks:lines:38:38` (generator line using
  `raw.splitlines()`). Contract: `version_diff.split_blocks` must split
  paragraphs and normalize horizontal whitespace without altering Unicode
  line-separator characters (U+2028/U+2029/U+0085) inside a block or converting
  them to `\n`, while preserving CRLF/CR handling, blank-paragraph splitting
  and empty/non-string behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v251/hidden/test_t1.py` (3 Unicode separator cases,
  multi-paragraph preservation, whitespace normalization, CRLF/CR splitting,
  empty/invalid input controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://mysimon-configurations-publicly-december.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 171.7 s; wall 187.4 s (run summary 190.4 s); model calls 4,
  edit steps 1, `diff_lines: 15`, errors `[]`.
- Trace: baseline `3 passed, 4 failed`; plan; model raw proposed a standalone
  `block = "\n".join(...)` using `raw.splitlines(keepends=True)`; selector
  expanded to `lines:38:40`; edit failed hidden `0 passed / 7 failed`; both
  repair rounds resubmitted the same body (final `0 passed / 7 failed`).
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`raw.split("\n")` instead of
  `raw.splitlines()`) is applied to `src/atomzero/version_diff.py`; hidden
  tests placed in NEW separate file `tests/test_version_diff_split_blocks.py`;
  targeted `tests/test_version_diff.py tests/test_version_diff_split_blocks.py`
  **24 passed** (7 hidden).
- Real-issue tally after v251: **112/229** (v250 112/228, v251 0/1).

Artifacts: `data/cava_selfmaint_v251/results/`.
