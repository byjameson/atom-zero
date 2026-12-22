# RESULT: Cava Agent self-maintenance gate v328 - 1/1 PASS

Status 2026-12-22: v328 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `b753a06d` (package commit `5d9f6813`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 9 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/jobs.py:JobReceipt.validate:lines:168:177`.
  Contract: task `jobs_jobreceipt_validate_digest_newline`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v328/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 58.3 s; wall 80.4 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit changed HEX64_RE match to fullmatch for spec_digest
  (diff_lines 13); all 15 hidden tests passed on first attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jobs.py`; hidden tests
  placed in NEW separate file `tests/test_jobs_jobreceipt_validate_digest_newline.py`.
- Targeted tests: `tests/test_jobs.py tests/test_jobs_spec_input_hash_newline.py
  tests/test_jobs_jobreceipt_validate_digest_newline.py` **65 passed** (50 prior
  + 15 hidden).
- Real-issue tally after v328: **152/306** (v327 151/305, v328 1/1 pass).

Artifacts: `data/cava_selfmaint_v328/results/`.
