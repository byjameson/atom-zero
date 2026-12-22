# RESULT: Cava Agent self-maintenance gate v281 - 0/1 FAIL

Status 2026-12-22: v281 **failed 0/1** in the bounded unattended session on
the live Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both
model and repair returned malformed/empty fenced blocks, so no edit was
applied; the hidden tests stayed at their baseline counts. The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `46d3d91c` (package commit `8f5c9dc6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 5 passed,
  reference hidden 14 passed, selector resolved `(1214, 1215)` 2 lines,
  targeted `agent_runtime` tests 66 passed).
- Selector: `--replace-region
  src/atomzero/agent_runtime.py:AgentSession._preview_delete_task:lines:1214:1215`
  (inline task lookup generator). Contract: `_preview_delete_task` must
  tolerate malformed session task entries and unconvertible/non-finite task
  ids by skipping invalid entries and returning the existing "I could not find
  that task." reply instead of leaking ValueError, AttributeError, TypeError
  or OverflowError, while preserving valid preview and pending-delete
  behavior.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v281/hidden/test_t1.py` (non-numeric/non-mapping/
  non-finite entries, invalid/non-finite target ids, non-list tasks, plus
  valid-preview, missing-task, post-target malformed, numeric-string id and
  stale-pending-action controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://laugh-states-medium-seeking.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 345.2 s; wall 380.2 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `9 failed, 5 passed`; plan; model raw output began with
  malformed concatenated fence markers (```` ``` ```python ... ````) and
  yielded no fenced replacement block (`ValueError: empty region block`);
  repair raw output repeated prompt/instructions with no valid block and
  failed the same way; final hidden remained `9 failed, 5 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: the reference fix (convert target id defensively, iterate
  tasks with dict checks and exception-guarded id conversion, skip malformed
  entries, return existing not-found reply and clear stale pending action)
  applied to `src/atomzero/agent_runtime.py`; hidden tests placed in NEW
  separate file `tests/test_agent_runtime_preview_delete_task.py`; targeted
  `tests/test_agent_runtime.py tests/test_agent_runtime_unicode_digits.py
  tests/test_agent_runtime_preview_delete_task.py` **80 passed** (14 hidden).
- Real-issue tally after v281: **123/259** (v280 123/258, v281 0/1 fail).
- v282 was not run in this session because `unattended_loop.py` stopped after
  `max-failures 2`; it remains unconsumed and is run separately on the same
  still-live endpoint.

Artifacts: `data/cava_selfmaint_v281/results/`.
