# RESULT: Cava Agent self-maintenance gate v194 - 0/1

Status 2026-12-20: v194 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
and repair returned empty/fence-only region blocks and were rejected with
`ValueError: empty region block` (`diff_lines: 0`). The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `f4e9728e` (package commit `220fe3d6`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 13 failed / 2 passed,
  reference hidden 15 passed, selector span `(104,110)`, targeted
  `tests/test_memory_ledger.py` 4 passed).
- Selector: `--replace-region
  src/atomzero/memory_ledger.py:MemoryLedger.read:lines:104:110` (complete
  statements; contract: validate every parsed ledger line is a JSON object
  before applying `op`/`scope` filters, raising `MemoryLedgerError` with the
  line number for non-object entries regardless of filters, preserving valid
  filtered reads and malformed-JSON handling).
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v194/hidden/test_t1.py` (12 parametrized non-object
  entry x filter combinations; later malformed line under filter; valid
  filtered read/malformed JSON control; unfiltered read/verify control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://generators-baskets-sku-figured.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 267.5 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `2 passed, 13 failed`; plan; model output was prompt echo
  plus empty ```` ```python ```` fences, edit failed with
  `ValueError: empty region block`; repair model returned another empty
  region block and repair failed identically; final hidden report stayed
  `2 passed / 13 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (move `isinstance(event, dict)` validation
  ahead of `op`/`scope` filter checks, raising `MemoryLedgerError` with line
  number) is applied to `src/atomzero/memory_ledger.py`; the hidden tests are
  added to `tests/test_memory_ledger.py` (19 passed).
- Real-issue tally after v194: **94/172** (v193 94/171, v194 0/1).

Artifacts: `data/cava_selfmaint_v194/results/`.
