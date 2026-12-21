# RESULT: Cava Agent self-maintenance gate v256 - 1/1 PASS

Status 2026-12-21: v256 **passed 1/1** in the bounded unattended session on the
live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single
model edit rewrote the import loop to reject non-object rows with
`ValueError(f"{key} entries must be objects")` before assigning `clean[key]`,
and all 9 hidden tests passed on the first attempt with no repair round. The
real reference fix is applied to the product. No capability claim follows.

- Base commit: `34302722` (package commit `0f3e7f0c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 4 passed,
  reference hidden 9 passed, selector resolved `(259, 267)` 9 lines, targeted
  `tests/test_chat_human.py tests/test_real_issue_regressions.py` 143 passed).
- Selector: `--replace-region
  src/atomzero/chat_human.py:ChatHuman.import_memory:lines:259:267` (import
  loop with row filtering). Contract: `ChatHuman.import_memory` must reject
  non-object entries inside `facts`, `episodes` or `tasks` with `ValueError`
  before replacing `self.data` or writing the memory file, while preserving
  valid imports, list/size validation, and existing memory on failure.
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v256/hidden/test_t1.py` (non-object rows per key,
  mixed valid/invalid rejection with state/file unchanged, valid/non-list/
  top-level controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://levels-actively-chicago-entertaining.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 113.8 s; wall 130.4 s (run summary 139.6 s); model calls 2,
  edit steps 1, `diff_lines: 27`, errors `[]`.
- Trace: baseline `4 passed, 5 failed`; plan; model raw replaced the loop with
  `clean_rows` validation raising `ValueError(f"{key} entries must be
  objects")` and deep-copying valid rows; edit passed and hidden was
  `9 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (check `any(not isinstance(row, dict) ...)`
  before `clean[key]`) is applied to `src/atomzero/chat_human.py`; hidden
  tests placed in NEW separate file `tests/test_chat_human_import_memory.py`
  (avoids `research.chat_human` binding override in existing test file);
  targeted `tests/test_chat_human.py tests/test_real_issue_regressions.py
  tests/test_chat_human_import_memory.py` **152 passed** (9 hidden).
- Real-issue tally after v256: **115/234** (v255 114/233, v256 1/1 pass).

Artifacts: `data/cava_selfmaint_v256/results/`.
