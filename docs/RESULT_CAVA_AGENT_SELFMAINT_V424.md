# RESULT: Cava Agent self-maintenance gate v424 - 1/1 FAIL

Status 2026-12-24: v424 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: region block does not parse: expected an indented block after 'for' statement on line 1`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `471eec0e` (package commit `9b70bdae`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/neural_embedder.py:NeuralReranker.rerank:lines:110:110`.
  Contract: non-positive `k` must return `[]`; positive/default ordering, precomputed `neural_score` handling, tie order, empty hits and input immutability stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v424/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates32` / `noble-raven-b6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 97.1 s; wall 119.6 s; model calls 3, edit steps 2, errors `["ValueError: region block does not parse: expected an indented block after 'for' statement on line 1 (<unknown>, line 1)", "ValueError: region block does not parse: expected an indented block after 'for' statement on line 1 (<unknown>, line 1)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/neural_embedder.py` (`rerank` clamps k with `max(0, k)`); hidden tests placed in
  new separate file `tests/test_neural_reranker_rerank_negative_k.py`.
- Targeted tests: `tests/test_neural_reranker*.py`, `test_jepa_rerank.py` **37 passed** (existing + 13 hidden).
- Real-issue tally after v424: **193/402**.

Artifacts: `data/cava_selfmaint_v424/results/`; session summary `tmp/unattended_v424_427.json` (stopped_reason `too-many-failures`, wall 496.6 s).
