# RESULT: Cava Agent self-maintenance gate v491 - 0/1 FAIL

Status 2026-12-24: v491 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates48`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The first edit returned a full function definition and was rejected by the region shape guard; the repair applied `unicodedata.normalize('NFKC', str(text))` without case folding or falsy handling, so Turkish dotted-I tokens and `None`/falsy inputs still failed hidden tests; the second repair returned the same block (`edit produced no change`). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `a80bbf1f` (package commit `0f1e6951`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/conversation_memory.py:_tokens:lines:162:162`.
  Contract: `_tokens()` folds Turkish dotted `İ` and ASCII `I` to `i` without
  splitting words (including combining `i`+U+0307 sequences), stringifies
  truthy non-string input safely, returns `[]` for falsy input, and keeps
  ASCII/punctuation/digit/underscore tokenization, `_key`, `_stems`, key limits
  unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v491/hidden/test_t1.py` (base 5 passed/7 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates48` / `cosmic-wolf-08` (node lunar-wolf-1d,
  94.70.140.195:20100, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 70.8 s (gate 92.4 s); model calls 4, edit steps 2, errors
  `["ValueError: region block must contain statements, not a full function/class", "ValueError: edit produced no change"]`,
  diff_lines 16.
- Model diff: `from unicodedata import normalize; normalized_text =
  normalize('NFKC', str(text)); return WORD_RE.findall(normalized_text)` —
  no lowercasing/Turkish folding and `str(None)` becomes "None".
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/conversation_memory.py`
  (`turkish_lower(str(text or ""))`); hidden tests placed in new separate file
  `tests/test_conversation_memory_tokens_turkish_dotted_i_nonstr.py`.
- Targeted tests (main, fix sonrası): conversation_memory+cava_agent+priority
  group **138 passed**; combined audit82 targeted group **576 passed in 33.78s**.
- Real-issue tally after v491: **224/466**.

Artifacts: `data/cava_selfmaint_v491/results/`; session summary `tmp/unattended_v488_491.json` (1/4 PASS, wall 397.4 s, stopped_reason `completed`).
