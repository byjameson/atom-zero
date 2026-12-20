# RESULT: Cava Agent self-maintenance gate v187 - 0/1

Status 2026-12-20: v187 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both model
region edits failed parsing with `ValueError: empty region block`
(`diff_lines: 0`). The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `e76c844f` (package commit `2204ab20`); `gate_loop --validate`
  reported `verdict: ok` before the run.
- Selector: `--replace-region
  src/atomzero/conversation_memory.py:ConversationMemory.add_record:lines:234:240`
  (contract: persist incoming `value` and refresh its FTS row on same-key
  merge while preserving evidence/tag/confidence merging).
- Hidden tests: 3 tests in `data/cava_selfmaint_v187/hidden/test_t1.py`
  (merge same key updates value and FTS; updated constraint value reaches
  record and context; identical value still merges and keeps updated tags).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://waiting-analyzed-december-coffee.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 294.5 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 2 failed`; plan, model replace region on
  `add_record` selector `lines:234:240`, edit failed with
  `ValueError: empty region block`; repair model call produced another empty
  region block, and final hidden report stayed `1 passed, 2 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (UPDATE records sets `value` too, and FTS
  replace runs when a tag was added or the value changed, using the new
  value) is applied to `src/atomzero/conversation_memory.py`; the three
  hidden tests are added to `tests/test_conversation_memory.py`
  (34 passed in that file; 89 passed across conversation_memory +
  jepa_doc_memory + jepa_rerank + doc_memory + neural_reranker).
- Real-issue tally after v187: **91/165** (v186 91/164, v187 0/1).

Artifacts: `data/cava_selfmaint_v187/results/`.
