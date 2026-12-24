# RESULT: Cava Agent self-maintenance gate v445 - 1/1 PASS

Status 2026-12-24: v445 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates37`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit normalized `None`/`False`/`0` metadata to empty strings in `_hit_context()` and all 11 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `adfd662a` (package commit `3d28f898`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/claims.py:_hit_context:lines:111:114`.
  Contract: None/0/False title/section/chunk must contribute empty strings; valid metadata joining, link_evidence supported/weak/unsupported behavior and non-string/blank chunk skipping stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v445/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates37` / `eager-orbit-da` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 68.0 s; model calls 2, edit steps 1, errors `[]`, diff_lines 25.
- Model diff: explicit `if title/section/chunk is None or is False or == 0: ... = ""` checks in `_hit_context`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/claims.py`
  (`str(hit.get(...) or "")` for title/section/chunk); hidden tests placed in
  new separate file `tests/test_claims_hit_context_none_metadata_coercion.py`.
- Targeted tests: claims pattern group (4 files including 11 hidden) **48 passed**.
- Real-issue tally after v445: **201/420**.

Artifacts: `data/cava_selfmaint_v445/results/`; session summary `tmp/unattended_v444_447.json`.
