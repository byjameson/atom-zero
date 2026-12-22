# RESULT: Cava Agent self-maintenance gate v282 - 0/1 FAIL

Status 2026-12-22: v282 **failed 0/1** in a separate single-gate run on the
still-live Colab T4 endpoint exposed through a Cloudflare quick tunnel (the
earlier unattended session stopped after `max-failures 2` following v280/v281).
The model edit applied but did not fix the hidden failures, and the repair
produced no change. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `46d3d91c` (package commit `8f5c9dc6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 4 passed,
  reference hidden 7 passed, selector resolved `(1030, 1031)` 2 lines,
  targeted `agent_runtime` tests 66 passed).
- Selector: `--replace-region
  src/atomzero/agent_runtime.py:AgentSession._preview_prune_reports:lines:1030:1031`
  (`archive.list(limit=100)` comprehension). Contract: `_preview_prune_reports`
  must preview every missing-entry candidate that `WeeklyReportArchive.prune()`
  will remove (up to the archive's 500-entry capacity), with counts matching
  the subsequent apply, while preserving existing entries and the
  small-missing-set/empty/malformed-archive replies.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v282/hidden/test_t1.py` (105 missing, 120 missing
  preview/apply match, 3 existing + 102 missing; plus small-set, no-missing,
  non-mutation and malformed-archive controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://laugh-states-medium-seeking.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 208.2 s; wall 228.0 s; model calls 4, edit steps 2,
  `diff_lines: 14`, errors `["ValueError: edit produced no change"]`.
- Trace: baseline `3 failed, 4 passed`; plan; model edit used
  `archive.list(limit=None)` (clamped by the archive list implementation)
  instead of scanning `archive.reports`, leaving hidden at `3 failed, 4 passed`
  with matches still capped; repair returned the same `limit=None` block and
  failed `ValueError: edit produced no change`; final hidden remained
  `3 failed, 4 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: the reference fix (scan `archive.reports` directly with the
  same `not raw or not Path(raw).is_file()` missing predicate as `prune()`,
  marking entries `exists: False`) applied to `src/atomzero/agent_runtime.py`;
  hidden tests placed in NEW separate file
  `tests/test_agent_runtime_preview_prune_reports.py`; targeted
  `tests/test_agent_runtime.py tests/test_agent_runtime_unicode_digits.py
  tests/test_agent_runtime_preview_delete_task.py
  tests/test_agent_runtime_preview_prune_reports.py` **87 passed**
  (80 prior + 7 hidden).
- Real-issue tally after v282: **123/260** (v281 123/259, v282 0/1 fail).

Artifacts: `data/cava_selfmaint_v282/results/`.
