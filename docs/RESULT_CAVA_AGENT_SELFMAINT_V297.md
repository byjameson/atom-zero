# RESULT: Cava Agent self-maintenance gate v297 - 0/1 FAIL

Status 2026-12-22: v297 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model edit
failed the shape guard (`return paths decreased (1 -> 0); final return/raise
removed`) because it returned only a placeholder comment fence, and repair
produced an empty region block; no diff was applied and hidden tests stayed at
baseline. The real reference fix is applied to the product. No capability
claim follows.

- Base commit: `16691f8b` (package commit `2cd5bc79`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 13 failed / 3 passed,
  reference hidden 16 passed, selector resolved `(96, 101)` 6 lines, targeted
  accepted_tools tests 32 passed).
- Selector: `--replace-region src/atomzero/accepted_tools.py:_compile:lines:96:101`.
  Contract: `_compile` must require `version` to be an integer (not bool),
  raising `AcceptedToolError` for fractional, boolean, string, None or
  non-finite version values instead of silently coercing them or leaking raw
  TypeError/ValueError/OverflowError through `load_tools`; valid integer
  versions, missing version default 1, bundled tools and existing validation
  remain unchanged.
- Hidden tests: 16 collected tests in
  `data/cava_selfmaint_v297/hidden/test_t1.py` (13 defect tests + 3 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://libs-buyers-bizrate-neural.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 279.6 s; wall 298.8 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `["ValueError: shape check failed: return paths
  decreased (1 -> 0); final return/raise removed", "ValueError: empty region
  block"]`.
- Trace: baseline `13 failed, 3 passed`; plan; model raw returned a fenced
  placeholder comment (`# Your replacement code here`) with repeated empty
  fences, rejected by shape guard; repair returned repeated empty fences and
  failed `ValueError: empty region block`; final hidden remained `13 failed, 3
  passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (validate `raw_version = item.get("version", 1)`
  is an int and not bool, otherwise raise
  `AcceptedToolError(f"{name}: version must be an integer")`, store validated
  integer) applied to `src/atomzero/accepted_tools.py`; hidden tests placed in
  NEW separate file `tests/test_accepted_tools_version_validation.py`;
  targeted `tests/test_accepted_tools.py
  tests/test_accepted_tools_load_entries.py
  tests/test_accepted_tools_version_validation.py` **48 passed** (32 prior +
  16 hidden).
- Real-issue tally after v297: **132/275** (v296 132/274, v297 0/1 fail).

Artifacts: `data/cava_selfmaint_v297/results/`.
