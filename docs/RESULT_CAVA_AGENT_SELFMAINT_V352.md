# RESULT: Cava Agent self-maintenance gate v352 - 1/1 PASS

Status 2026-12-23: v352 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to `http://127.0.0.1:18001/generate`). The first edit did not satisfy the hidden tests; the repair edit fixed the capability branch and all 6 hidden tests passed. The reference fix is applied to the product; no capability claim follows.

- Base commit: `0a28e8c4` (package commit `849b1c1f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/identity_router.py:route_identity:lines:199:201`. Contract: `identity_router_capability_help_me_with`.
- Hidden tests: 6 collected tests in `data/cava_selfmaint_v352/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates15` / `cosmic-matrix-54` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 175.6 s; wall 258.7 s; model calls 3,
  edit steps 1, errors `[]`.
- Trace: baseline 3 failed / 3 passed; first edit (diff_lines 13) changed only 1 line and still failed (3 failed / 3 passed); repair edit tightened the capability branch and passed 6/6.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/identity_router.py`; hidden tests placed in
  NEW separate file `tests/test_identity_router_capability_help_me_with.py`.
- Targeted tests: `tests/test_identity_router.py tests/test_identity_router_capability_help_me_with.py` **36 passed**
  (30 prior + 6 hidden).
- Real-issue tally after v352: **162/330**.

Artifacts: `data/cava_selfmaint_v352/results/`.
