# RESULT: Cava Agent self-maintenance gate v414 - 1/1 FAIL

Status 2026-12-23: v414 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit attempt was rejected with `ValueError: region block must contain statements, not a full function/class` and the second with `SyntaxError: invalid syntax (<unknown>, line 206)`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `a97832b9` (package commit `da780f29`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/claims.py:_comparison_features:lines:206:207`.
  Contract: Turkish dotted-I entities must fold to the same ASCII `i` form as `Istanbul`/`i` and be detected as shared entities in `compare_claims`; ASCII/other entities, lowercase sorting and existing conflict rules stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v414/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates29` / `noble-orbit-0f` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 100.4 s; wall 133.4 s; model calls 3, edit steps 2, errors `["ValueError: region block must contain statements, not a full function/class", "SyntaxError: invalid syntax (<unknown>, line 206)"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/claims.py` (`_comparison_features` strips U+0307 after lowercasing entities); hidden tests placed in
  new separate file `tests/test_claims_comparison_features_turkish_entity_fold.py`.
- Targeted tests: `tests/test_claims*.py`, `test_rag_rerank.py` **42 passed** (existing + 11 hidden).
- Real-issue tally after v414: **189/392**.

Artifacts: `data/cava_selfmaint_v414/results/`; session summary `tmp/unattended_v412_415.json` (stopped_reason `completed`, wall 489.5 s).
