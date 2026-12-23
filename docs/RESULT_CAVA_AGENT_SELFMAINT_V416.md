# RESULT: Cava Agent self-maintenance gate v416 - 1/1 PASS

Status 2026-12-23: v416 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model appended an `unexpected output: <name>` check for undeclared `receipt.outputs` keys (with a redundant repeated declared-output loop) and hidden tests passed.

- Base commit: `abdbfd72` (package commit `ec9482b1`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jobs.py:verify_receipt:lines:256:256`.
  Contract: any `receipt.outputs` key not declared in `spec.outputs` must be reported (`unexpected output: <name>`) and make `ok` false; valid declared hashes, mismatch/missing-hash/missing-file problems and receipt validation stay unchanged.
- Hidden tests: 11 collected tests in `data/cava_selfmaint_v416/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates30` / `brave-orbit-c0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 79.9 s; wall 105.6 s; model calls 2, edit steps 1, errors `[]`, diff_lines 37.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jobs.py` (declared set check + unexpected output problem); hidden tests placed in
  new separate file `tests/test_jobs_verify_receipt_undeclared_outputs.py`.
- Targeted tests: `tests/test_jobs*.py` **88 passed** (existing + 11 hidden).
- Real-issue tally after v416: **191/394**.

Artifacts: `data/cava_selfmaint_v416/results/`; session summary `tmp/unattended_v416_419.json` (stopped_reason `completed`, wall 500.1 s).
