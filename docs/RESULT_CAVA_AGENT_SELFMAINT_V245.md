# RESULT: Cava Agent self-maintenance gate v245 - 0/1

Status 2026-12-21: v245 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
Both the first model output (679-char raw) and the repair round replaced the
two-line `for ... enumerate(target.read_text(...).splitlines(), start=1):`
header without the indented loop body, so both failed
`ValueError: region block does not parse: expected an indented block after
'for' statement on line 1 (<unknown>, line 1)`. Hidden stayed at baseline
2 passed / 4 failed (`diff_lines: 0`). The real reference fix is applied to
the product. No capability claim follows.

- Base commit: `229aa648` (package commit `380c1887`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 2 passed,
  reference hidden 6 passed, selector resolved `(29, 30)` 2 lines, targeted
  `tests/test_trend.py` 6 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/trend.py:_load_ledger:lines:29:30` (the `splitlines()` loop
  lines). Contract: `trend._load_ledger` must split records only on actual
  newline characters so valid Unicode line-separator characters inside JSON
  strings load unchanged, while preserving blank-line skipping, CRLF, BOM,
  missing-file and invalid-entry behavior.
- Hidden tests: 6 collected tests in
  `data/cava_selfmaint_v245/hidden/test_t1.py` (3 Unicode line separators
  U+2028/U+2029/U+0085 preserved; BOM + U+2028; controls normal/CRLF/blank/
  missing file; invalid JSON and non-object rejection).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://nested-working-vintage-bases.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 109.7 s; wall 126.7 s; model calls 3, edit steps 2,
  `diff_lines: 0`; errors `["ValueError: region block does not parse: expected
  an indented block after 'for' statement on line 1 (<unknown>, line 1)",
  same]`.
- Trace: baseline `2 passed, 4 failed`; plan; first raw 679 chars included
  prompt echo + header-only `for` without body -> parse rejected; repair raw
  120 chars header-only `for ... split('\n')` -> rejected; final hidden
  `2 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`splitlines()` -> `split("\n")`) is applied
  to `src/atomzero/trend.py`; the 6 hidden tests are appended to
  `tests/test_trend.py` (**12 passed**).
- Real-issue tally after v245: **111/223** (v244 111/222, v245 0/1).

Artifacts: `data/cava_selfmaint_v245/results/`.
