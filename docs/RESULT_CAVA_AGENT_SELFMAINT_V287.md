# RESULT: Cava Agent self-maintenance gate v287 - 0/1 FAIL

Status 2026-12-22: v287 **failed 0/1** in the bounded unattended session on the
Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model and
repair returned malformed/empty fenced blocks with no edit applied; hidden
tests stayed at baseline. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `00dfc179` (package commit `99aa1e4c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved `(343, 344)` 2 lines, targeted
  chat_human tests 11 passed).
- Selector: `--replace-region
  src/atomzero/chat_human.py:ChatHuman.add_task:lines:343:344`. Contract:
  `ChatHuman.add_task` must never return an ID that already belongs to a
  persisted task when `next_task` is missing, stale, or below the maximum
  existing task ID (including after `import_memory` with tasks but omitted
  `next_task`, or stale memory files), while preserving a high valid
  `next_task`, skipping malformed task rows, and keeping normal sequential
  IDs (1, 2, ...).
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v287/hidden/test_t1.py` (5 defect tests + 3 controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://plc-longitude-chemistry-wonder.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 314.2 s; wall 329.8 s; model calls 3, edit steps 2,
  `diff_lines: 0`, errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `5 failed, 3 passed`; plan; model raw output repeated prompt
  text with many empty ```python fence blocks and yielded no replacement block
  (`ValueError: empty region block`); repair repeated the same pattern and
  failed identically; final hidden remained `5 failed, 3 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix (defensively parse `next_task` with
  `try/except (TypeError, ValueError, OverflowError)` defaulting to 1, scan task
  rows with dict/id exception guards, raise `tid` to `max(existing id)+1` before
  `next_task = tid + 1`) applied to `src/atomzero/chat_human.py`; hidden tests
  placed in NEW separate file `tests/test_chat_human_add_task_duplicate_id.py`;
  combined targeted chat_human run (existing targeted + v286/v287 hidden files)
  **28 passed**.
- Real-issue tally after v287: **125/265** (v286 125/264, v287 0/1 fail).

Artifacts: `data/cava_selfmaint_v287/results/`.
