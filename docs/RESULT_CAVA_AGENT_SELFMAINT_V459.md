# RESULT: Cava Agent self-maintenance gate v459 - 1/1 PASS

Status 2026-12-24: v459 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates40`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit changed the `_char_ngrams()` words regex to `(str(text) if text else "").lower()`, folding falsy/None text to empty, and all 10 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `7d5147e4` (package commit `74441fd3`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/doc_memory.py:_char_ngrams:lines:83:83`.
  Contract: None/falsy text must fold to empty ngrams/zero vector/zero similarity; valid strings, case folding, truthy non-string coercion, whitespace/punctuation-only text and custom dims stay unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v459/hidden/test_t1.py` (base 6 failed/4 passed; fixed 10 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates40` / `swift-orbit-7a` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 61.7 s; model calls 2, edit steps 1, errors `[]`,
  diff_lines 13.
- Model diff: `words = re.findall(r"[^\W_]+", (str(text) if text else "").lower(), re.UNICODE)`
  (literal `(str(text) if text else "")`).
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/doc_memory.py`
  (`str(text or "").lower()`); hidden tests placed in new separate file
  `tests/test_doc_memory_char_ngrams_none_text_coercion.py`.
- Targeted tests: doc_memory/neural_reranker/rag_rerank group (5 existing +
  10 hidden) **114 passed**.
- Real-issue tally after v459: **209/434**.

Artifacts: `data/cava_selfmaint_v459/results/`; session summary `tmp/unattended_v456_459.json` (3/4 PASS, wall 452.4 s, stopped_reason `completed`).
