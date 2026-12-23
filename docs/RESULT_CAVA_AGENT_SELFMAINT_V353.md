# RESULT: Cava Agent self-maintenance gate v353 - 1/1 PASS

Status 2026-12-23: v353 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The first edit validated string chunks and all 5 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `0a28e8c4` (package commit `849b1c1f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/claims.py:link_evidence:lines:158:161`. Contract: `claims_link_evidence_non_string_chunk`.
- Hidden tests: 5 collected tests in `data/cava_selfmaint_v353/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates15` / `cosmic-matrix-54` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 128.6 s; wall 175.5 s; model calls 2,
  edit steps 1, errors `[]`.
- Trace: baseline 2 failed / 3 passed; first edit (diff_lines 15) validated string chunks and passed 5/5 in one round.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/claims.py`; hidden tests placed in
  NEW separate file `tests/test_claims_link_evidence_non_string_chunk.py`.
- Targeted tests: `tests/test_claims.py tests/test_claims_link_evidence_non_string_chunk.py` **26 passed**
  (21 prior + 5 hidden).
- Real-issue tally after v353: **163/331**.

Artifacts: `data/cava_selfmaint_v353/results/`.
