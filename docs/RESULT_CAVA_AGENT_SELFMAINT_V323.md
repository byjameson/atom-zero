# RESULT: Cava Agent self-maintenance gate v323 - 1/1 PASS

Status 2026-12-22: v323 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 14 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `6b024bb4` (package commit `e04e1453`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed, 5 passed;
  reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/memory_ledger.py:MemoryLedger.append:lines:74:88`.
  Contract: task `memory_ledger_non_mapping_content_bypass`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v323/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates5` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 63.3 s; wall 94.3 s; model calls 2, edit steps 1,
  `diff_lines: 23`, errors `[]`.
- Trace: model edit added mapping validation for before/after/meta before
  writing the ledger (diff_lines 23); all 14 hidden tests passed on first
  attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/memory_ledger.py`;
  hidden tests placed in NEW separate file
  `tests/test_memory_ledger_non_mapping_content_bypass.py`.
- Targeted tests: `tests/test_memory_ledger.py
  tests/test_memory_ledger_non_mapping_content_bypass.py` **44 passed** (30
  prior + 14 hidden).
- Real-issue tally after v323: **150/301** (v322 149/300, v323 1/1 pass).

Artifacts: `data/cava_selfmaint_v323/results/`.
