# RESULT: Cava Agent self-maintenance gate v188 - 0/1

Status 2026-12-20: v188 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model
produced the semantically intended fix on both attempts (`try:
self.forget(indexed_source)` / `except SourceNotFound: pass` / `return {`),
but the selected region ended at the `return {` header, cutting off the
duplicate-result dictionary body, so both edits failed region parsing with
`ValueError: region block does not parse: '{' was never closed`
(`diff_lines: 0`). The real reference fix is applied to the product. This is
a selector-design lesson, not a capability claim.

- Base commit: `a3c77238` (package commit `39633a0f`); `gate_loop --validate`
  reported `verdict: ok` before the run.
- Selector: `--replace-region
  src/atomzero/doc_memory.py:DocMemory.add_file_result:lines:984:985`
  (the `if duplicates: return {` header). Lesson for future class-method
  region gates: select the whole statement/if-block including the full
  `return { ... }` dictionary (e.g. `lines:984:995`) so the replacement
  block is syntactically complete on its own.
- Hidden tests: 3 tests in `data/cava_selfmaint_v188/hidden/test_t1.py`
  (sync directory removes stale source when file becomes duplicate;
  add_file_result dedupe removes previous source contents; fresh duplicate
  is still skipped and repeat sync is stable).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://cameron-ira-hat-coral.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 99.5 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 2 failed`; plan, model region edit on
  `add_file_result` selector `lines:984:985` failed with
  `ValueError: region block does not parse: '{' was never closed (line 6)`;
  repair model returned the same intended block and failed the same parse
  error; final hidden report stayed `1 passed, 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (on a cross-source duplicate under
  `dedupe_across_sources=True`, call `self.forget(indexed_source)` inside
  `try/except SourceNotFound` before returning the duplicate result so stale
  chunks/metadata are removed and old sources are neither searchable nor in
  `source_evidence`) is applied to `src/atomzero/doc_memory.py`; the three
  hidden tests are added to `tests/test_doc_memory.py` (44 passed across
  test_doc_memory.py + test_jepa_doc_memory.py; 67 passed across
  doc_memory + jepa_doc_memory + doc_ingest + timeline).
- Real-issue tally after v188: **91/166** (v187 91/165, v188 0/1).

Artifacts: `data/cava_selfmaint_v188/results/`.
