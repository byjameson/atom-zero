# RESULT: Cava Agent self-maintenance gate v263 - 1/1 PASS

Status 2026-12-22: v263 **passed 1/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single
model edit changed `splitlines()` to `split('\n')` in `_load_examples`, and all
12 hidden tests passed on the first attempt with no repair round. The real
reference fix is applied to the product. No capability claim follows.

- Base commit: `b58c7ce2` (package commit `98fd63d4`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 6 passed,
  reference hidden 12 passed, selector resolved `(596, 598)` 3 lines, targeted
  `tests/test_adapter_candidates.py` 46 passed).
- Selector: `--replace-region
  src/atomzero/adapter_candidates.py:_load_examples:lines:596:598` (enumerate
  header and blank-line guard). Contract:
  `adapter_candidates._load_examples` (used by `load_examples`) must split
  JSONL records only on actual LF newlines so U+2028/U+2029/U+0085 inside JSON
  strings and keys are preserved for files and stdin, while keeping UTF-8 BOM
  handling, blank-line skipping, CRLF/no-trailing-newline support,
  malformed-JSON/non-object `ValueError`, and empty-file `[]`.
- Hidden tests: 12 collected tests in
  `data/cava_selfmaint_v263/hidden/test_t1.py` (U+2028/U+2029/U+0085 in values
  and keys, multi-record blank line, stdin U+2028, CRLF/blank/no-trailing-
  newline/empty/escaped-ascii/malformed/non-object controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://unlock-cage-ste-reduces.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 72.1 s; wall 88.3 s (run summary 90.7 s); model calls 2,
  edit steps 1, `diff_lines: 13`, errors `[]`.
- Trace: baseline `6 passed, 6 failed`; plan; model raw replaced the region
  with `for number, line in enumerate(raw.split('\n'), start=1):` +
  `if not line.strip(): continue`; edit passed and hidden was `12 passed`; no
  repair needed.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (`splitlines()` -> `split("\n")`) applied to
  `src/atomzero/adapter_candidates.py`; hidden tests placed in NEW separate file
  `tests/test_adapter_load_examples_unicode.py`; targeted
  `tests/test_adapter_candidates.py tests/test_adapter_load_examples_unicode.py`
  **58 passed** (12 hidden).
- Real-issue tally after v263: **117/241** (v262 116/240, v263 1/1 pass).

Artifacts: `data/cava_selfmaint_v263/results/`.
