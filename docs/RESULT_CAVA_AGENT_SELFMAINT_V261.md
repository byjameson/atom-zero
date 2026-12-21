# RESULT: Cava Agent self-maintenance gate v261 - 0/1

Status 2026-12-21: v261 failed **0/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
attempts emitted only repeated empty fence markers with no Python body, so
edit and repair were rejected with `ValueError: empty region block` twice;
baseline and final hidden stayed at 7 passed / 6 failed with `diff_lines: 0`.
The real reference fix is applied to the product. No capability claim follows.

- Base commit: `e5bd6176` (package commit `4bccd519`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 7 passed,
  reference hidden 13 passed, selector resolved `(114, 116)` 3 lines, targeted
  `tests/test_accepted_tools.py` 19 passed).
- Selector: `--replace-region src/atomzero/accepted_tools.py:load_tools:lines:114:116`
  (tools dict + loop head). Contract: `accepted_tools.load_tools` must reject
  a malformed `tools` container that is not a list and any non-object `tools`
  entry with `AcceptedToolError`, while preserving valid tool
  loading/execution/routing, duplicate rejection, hash and required-field
  validation, and non-object top-level payload rejection.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v261/hidden/test_t1.py` (non-list string/null/mapping
  tools, non-object/mixed entries, valid package/empty/bundled/duplicate/hash/
  missing-field/non-object controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://palm-commented-wait-atlantic.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 286.0 s; wall 301.9 s (run summary 303.8 s); model calls 3,
  edit steps 2, `diff_lines: 0`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `7 passed, 6 failed`; plan; first raw repeated empty fence
  markers -> `empty region block`; repair same noise -> `empty region block`;
  final `7 passed, 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate `tools` list and dict entries before
  `_compile`) is applied to `src/atomzero/accepted_tools.py`; hidden tests
  placed in NEW separate file `tests/test_accepted_tools_load_entries.py`
  (avoids `_entry`/`_write` collisions); targeted
  `tests/test_accepted_tools.py tests/test_accepted_tools_load_entries.py`
  **32 passed** (13 hidden).
- Real-issue tally after v261: **116/239** (v260 116/238, v261 0/1).

Artifacts: `data/cava_selfmaint_v261/results/`.
