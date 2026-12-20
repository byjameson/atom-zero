# RESULT: Cava Agent self-maintenance gate v195 - 0/1

Status 2026-12-20: v195 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
and repair returned fence-only empty region blocks and were rejected with
`ValueError: empty region block` (`diff_lines: 0`). The real reference fix is
applied to the product. No capability claim follows.

- Base commit: `54354964` (package commit `6af3edac`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 1 failed / 4 passed,
  reference hidden 5 passed, selector span `(1647,1650)`, targeted
  `tests/test_doc_memory.py` 49 passed).
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.search:lines:1647:1650` (complete `if`
  block; contract: apply the document-kind filter before the FTS candidate
  limit so an indexed document is returned behind many higher-ranked teacher
  notes, preserving teacher filtering and legacy documents without `doc_meta`
  as documents).
- Hidden tests: 5 tests in `data/cava_selfmaint_v195/hidden/test_t1.py`
  (document kind filter before candidate limit rerank=False; with rerank;
  teacher filter scoped control; legacy doc without meta control; plain
  document kind search control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://meetings-fax-opposed-pink.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 324.8 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `4 passed, 1 failed`; plan; model output was 100+
  empty fenced blocks (`empty region block`), edit failed with
  `ValueError: empty region block`; repair model returned another empty
  fenced block and repair failed identically; final hidden report stayed
  `4 passed / 1 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (apply `kind` filter in SQL for
  `kind="document"` matching `doc_meta.kind = 'document'` OR legacy sources
  without `doc_meta`, instead of post-filter only) is applied to
  `src/atomzero/doc_memory.py`; the hidden tests are added to
  `tests/test_doc_memory.py` (54 passed).
- Real-issue tally after v195: **94/173** (v194 94/172, v195 0/1).

Artifacts: `data/cava_selfmaint_v195/results/`.
