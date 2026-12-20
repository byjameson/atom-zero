# RESULT: Cava Agent self-maintenance gate v211 - 1/1 passed

Status 2026-12-20: v211 **passed 1/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. On the
first edit the model returned replacement statements for the selected final
`return` statement adding `limit = int(limit)`, an early
`if limit <= 0: return []`, and `return entries[-limit:][::-1]`; all hidden
tests passed and no repair was needed. The real reference fix is applied to
the product. No capability claim follows from this single maintenance gate.

- Base commit: `3620313b` (package commit `4b4a282f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 5 passed,
  reference hidden 11 passed, selector resolved `(112, 112)` exact line,
  targeted `tests/test_memory_ledger.py` 19 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/memory_ledger.py:MemoryLedger.read:last_return` (line 112,
  `return entries[-max(1, int(limit)):][::-1]`). Contract: `MemoryLedger.read`
  must return `[]` for `limit <= 0` (including with `op`/`scope` filters)
  while preserving newest-first ordering, positive/default limits, filtering,
  and malformed-line validation.
- Hidden tests: 11 collected tests in
  `data/cava_selfmaint_v211/hidden/test_t1.py` (4 parametrized non-positive
  limit cases `[0, -1, -5, -50]`, 2 filtered non-positive limit cases,
  missing-ledger control, positive/default limit ordering control, positive
  filtered control, malformed JSON-object line validation under limit=0,
  invalid-JSON rejection under limit=-1).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://banners-high-upper-receptor.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` after 17 `URLError` polls.
- Wall time: task 89.7 s; model calls 2, edit steps 1, `diff_lines: 13`,
  `errors: []`.
- Trace: baseline `5 passed, 6 failed`; plan; model edit passed True and
  hidden tests reported `11 passed in 0.52s`; no repair steps.
- Decision: record **1/1**; task consumed.
- Product fix: the reference fix is applied to `src/atomzero/memory_ledger.py`;
  the 11 hidden tests are appended to `tests/test_memory_ledger.py`
  (**30 passed**).
- Real-issue tally after v211: **102/189** (v210 101/188, v211 1/1).

Artifacts: `data/cava_selfmaint_v211/results/`.
