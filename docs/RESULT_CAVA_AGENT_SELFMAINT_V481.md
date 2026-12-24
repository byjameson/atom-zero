# RESULT: Cava Agent self-maintenance gate v481 - 0/1 FAIL

Status 2026-12-24: v481 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates46`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit coerced `dim = int(dim)` before checking `dim <= 0`, so non-int values such as `2.5`, `"8"` and bool `True` were silently accepted instead of raising ValueError; hidden tests failed and the repair attempt was rejected with `ValueError: edit produced no change` (diff_lines 17). Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `2391250d` (package commit `3d6ffafc`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:embed_text:lines:95:95`.
  Contract: invalid dim (0, negative, bool, float, str, None, other non-int)
  must raise ValueError and never return a vector or leak another exception;
  default dim 512, dim=8/1, falsy text coercion and embedding_similarity stay
  unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v481/hidden/test_t1.py` (base 5 failed/5 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates46` / `brave-matrix-a3` (RTX 4090, $0.27/h),
  SSH port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 90.2 s (session wall 130.8 s); model calls 4, edit steps 2,
  errors `["ValueError: edit produced no change"]`, diff_lines 17.
- Model diff: `try: dim = int(dim) except (ValueError, TypeError): raise
  ValueError(...)` then `if dim <= 0: raise ValueError(...)`; coercion accepts
  float/string/bool inputs.
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`
  (`if isinstance(dim, bool) or not isinstance(dim, int) or dim < 1: raise
  ValueError(...)` before allocating the vector); hidden tests placed in new
  separate file `tests/test_doc_memory_embed_text_invalid_dim.py`.
- Targeted tests (main, fix sonrası): doc_memory pattern group **163 passed**
  (combined audit80 targeted group 747 passed in 71.23s).
- Real-issue tally after v481: **219/456**.

Artifacts: `data/cava_selfmaint_v481/results/`; session summary `tmp/unattended_v480_483.json` (2/4 PASS, wall 481.9 s, stopped_reason `completed`).
