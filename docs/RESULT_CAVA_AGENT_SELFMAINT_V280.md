# RESULT: Cava Agent self-maintenance gate v280 - 0/1 FAIL

Status 2026-12-22: v280 **failed 0/1** in the bounded unattended session on
the live Colab T4 endpoint exposed through a Cloudflare quick tunnel. The
model edit passed 9/10 hidden tests but committed/preserved the caller-owned
transaction wrongly (one control failed), and the repair produced no change.
The real reference fix is applied to the product. No capability claim follows.

- Base commit: `46d3d91c` (package commit `8f5c9dc6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, selector resolved `(2070, 2074)` 5 lines,
  targeted `doc_memory` tests 73 passed).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.integrity:lines:2070:2074` (FTS5
  integrity-check `try` block). Contract: `DocMemory.integrity` must remain
  read-only and leave the connection's transaction state unchanged after its
  FTS5 integrity check, so a clean check leaves `in_transaction` false and does
  not hold a write lock that blocks other connections, while still reporting
  orphan rows and FTS errors.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v280/hidden/test_t1.py` (clean/empty/orphan/repeated
  transaction clean, independent writer not locked, row-count/teacher/caller-
  transaction controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://laugh-states-medium-seeking.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 153.2 s; wall 169.7 s; model calls 3, edit steps 2,
  `diff_lines: 24`, errors `["ValueError: edit produced no change"]`.
- Trace: baseline `5 failed, 5 passed`; plan; model edit wrapped the check in
  `with self.con:` + `SAVEPOINT integrity_check` + `ROLLBACK TO SAVEPOINT`
  (no `RELEASE`); edit applied and hidden was `1 failed, 9 passed` — the
  control `test_control_caller_open_transaction_is_preserved` failed because
  exiting `with self.con:` committed the caller's open transaction
  (`assert mem.con.in_transaction is True` got `False`); repair returned the
  same block and failed `ValueError: edit produced no change`; final hidden
  remained `1 failed, 9 passed`.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: the reference fix (savepoint `SAVEPOINT atomzero_integrity_check`
  / `ROLLBACK TO` / `RELEASE` inside the existing try, preserving any
  caller-owned outer transaction and leaving a clean connection
  `in_transaction=False`) applied to `src/atomzero/doc_memory.py`; hidden
  tests placed in NEW separate file
  `tests/test_doc_memory_integrity_transaction.py`; targeted
  `tests/test_doc_memory.py tests/test_jepa_doc_memory.py
  tests/test_doc_memory_integrity_transaction.py` **83 passed** (10 hidden).
- Real-issue tally after v280: **123/258** (v279 123/257, v280 0/1 fail).

Artifacts: `data/cava_selfmaint_v280/results/`.
