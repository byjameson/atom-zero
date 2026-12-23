# RESULT: Cava Agent self-maintenance gate v413 - 1/1 FAIL

Status 2026-12-23: v413 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: shape check failed: return paths decreased (2 -> 1)`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a97832b9` (package commit `da780f29`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/conversation_memory.py:ConversationMemory._apply_classifier:lines:392:395`.
  Contract: malformed classifier results (str/bytes/mapping/non-iterable) must fail closed with no proposed tags; a list/tuple/set/generator of tag strings still adds tags and blank tags are ignored as before.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v413/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates29` / `noble-orbit-0f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 73.6 s; wall 98.0 s; model calls 3, edit steps 2, errors `["ValueError: shape check failed: return paths decreased (2 -> 1)", "ValueError: shape check failed: return paths decreased (2 -> 1)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/conversation_memory.py` (`_apply_classifier` rejects str/bytes/mapping returns and coerces iterables inside the existing try/except); hidden tests placed in
  new separate file `tests/test_conversation_memory_apply_classifier_malformed_return.py`.
- Targeted tests: `tests/test_conversation_memory*.py` **50 passed** (existing + 11 hidden).
- Real-issue tally after v413: **189/391**.

Artifacts: `data/cava_selfmaint_v413/results/`; session summary `tmp/unattended_v412_415.json` (stopped_reason `completed`, wall 489.5 s).
