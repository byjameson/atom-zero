# RESULT: Cava Agent self-maintenance gate v310 - 1/1 PASS

Status 2026-12-22: v310 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 14 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `55472fcd` (package commit `dd61c74a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed;
  reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/recall_router.py:_turns:lines:122:132`.
  Contract: task `recall_router_single_message_mapping`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v310/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 94.1 s; wall 124.7 s; model calls 2, edit steps 1,
  `diff_lines: 20`, errors `[]`.
- Trace: model edit added single-mapping handling in `_turns` (returns user
  content for role="user", ignores assistant/other); all 14 hidden tests passed
  on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/recall_router.py`
  (`_turns` accepts single message mapping consistently with sibling routers);
  hidden tests placed in NEW separate file
  `tests/test_recall_router_single_message_mapping.py`.
- Targeted tests: `tests/test_recall_router.py
  tests/test_recall_router_single_message_mapping.py` **41 passed** (27 prior
  + 14 hidden).
- Real-issue tally after v310: **141/288** (v309 140/287, v310 1/1 pass).

Artifacts: `data/cava_selfmaint_v310/results/`.
