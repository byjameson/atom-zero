# RESULT: Cava Agent self-maintenance gate v242 - 0/1

Status 2026-12-21: v242 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
The first model output (480-char raw) replaced the single loop line with the
whole loop body (`raw.split("\n")` plus duplicated loop statements), applying
with `diff_lines: 22` but regressing hidden from baseline 2 passed / 4 failed
to 1 passed / 5 failed. The two repair rounds (`splitlines(keepends=True)` +
`rstrip("\n")`, then `splitlines(keepends=False)`) still failed 5 of 6 hidden
tests (1 passed / 5 failed); `errors: []`. The real reference fix is applied
to the product. No capability claim follows.

- Base commit: `03723249` (package commit `b1a4b72b`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 2 passed,
  reference hidden 6 passed, selector resolved `(35, 35)` 1 line, targeted
  `tests/test_growth_report.py` 11 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/growth_report.py:_load_jsonl:lines:35:35` (the
  `raw.splitlines()` enumeration line). Contract: `growth_report._load_jsonl`
  must split records only on actual newline characters so valid Unicode
  line-separator characters inside JSON strings load unchanged, while
  preserving blank-line skipping, CRLF handling, stdin BOM handling and
  invalid-entry errors.
- Hidden tests: 6 collected tests in
  `data/cava_selfmaint_v242/hidden/test_t1.py` (3 Unicode separators
  U+2028/U+2029/U+0085 inside JSON string preserved; stdin BOM + U+2028;
  controls normal/CRLF/blank loading; invalid JSON and non-object rejection).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://thinking-day-inline-head.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 150.8 s; model calls 4, edit steps 1, `diff_lines: 22`,
  `errors: []`.
- Trace: baseline `2 passed, 4 failed`; plan; first raw 480 chars included
  full loop body + `raw.split("\n")`, applied and hidden became `1 passed, 5
  failed`; repair 1 `splitlines(keepends=True)` -> `1 passed, 5 failed`;
  repair 2 `splitlines(keepends=False)` -> `1 passed, 5 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`raw.split("\n")` only) is applied to
  `src/atomzero/growth_report.py`; the 6 hidden tests are appended to
  `tests/test_growth_report.py` (**17 passed**).
- Real-issue tally after v242: **110/220** (v241 110/219, v242 0/1).

Artifacts: `data/cava_selfmaint_v242/results/`.
