# RESULT: Cava Agent self-maintenance gate v493 - 1/1 PASS

Status 2026-12-24: v493 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates49`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model added `verify_ledger(ledger)` validation in `record_decision()` and raised ValueError on an invalid existing ledger; all 12 hidden tests passed on the first edit. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `1fdb5deb` (package commit `cdc791ab`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/improvement.py:record_decision:lines:762:765`.
  Contract: existing ledger entries validated before appending: forbidden
  content keys / non-dict / malformed / unknown-key / invalid-decision or
  version / partial gate entries raise ValueError and leave ledger unchanged;
  valid empty/non-empty ledgers still append a verify_ledger-ok record;
  non-list ledger and invalid action/decision/note/timestamp errors unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v493/hidden/test_t1.py` (base 6 passed/6 failed; fixed 12 passed).
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates49` / `noble-fox-9c` (node zesty-raven-1c,
  91.224.44.223:40500, RTX 4090), SSH port-forward
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Wall time: task 69.3 s (gate 94.3 s); model calls 2, edit steps 1, errors
  `[]`, diff_lines 15.
- Model diff: `validation_result = verify_ledger(ledger); if not
  validation_result["ok"]: raise ValueError("existing ledger entries are
  invalid")` (placed after action-mapping check) — hidden 12/12 passed on
  first edit.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: clean reference fix applied to `src/atomzero/improvement.py`;
  hidden tests placed in new separate file
  `tests/test_improvement_record_decision_invalid_existing_ledger.py`.
- Targeted tests (main, fix sonrası): improvement pattern group **194 passed**;
  combined audit83 targeted group **375 passed in 99.23s**.
- Real-issue tally after v493: **226/468**.

Artifacts: `data/cava_selfmaint_v493/results/`; session summary `tmp/unattended_v492_495.json` (3/4 PASS, wall 428.8 s, stopped_reason `completed`).
