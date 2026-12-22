# RESULT: Cava Agent self-maintenance gate v308 - 0/1 FAIL

Status 2026-12-22: v308 **failed 0/1** in the bounded unattended session; the model did not produce a passing edit, so baseline/final hidden remained failing. The real reference fix is applied to the product. Run on Lium RTX 4090
(same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded to
`http://127.0.0.1:18001/generate`). No capability claim follows.

- Base commit: `675035eb` (package commit `ef94a53f`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 8 failed, 6 passed; reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/aisc_spec.py:_validated_evidence:lines:94:101`. Contract: task `aisc_spec_validated_evidence_huge_int`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v308/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 131.1 s; wall 154.4 s; model calls
  3, edit steps 2, `diff_lines: 0`,
  errors `['ValueError: empty region block', 'ValueError: empty region block']`.
- Trace: Both model/repair attempts returned empty fenced blocks (`ValueError: empty region block`, `ValueError: empty region block`); `diff_lines: 0`, final hidden stayed 6 passed / 8 failed (baseline 6 passed / 8 failed).
- Decision: record **0/1 FAIL**; task consumed; no task reuse.
- Product fix: `src/atomzero/aisc_spec.py` `_validated_evidence` wraps `float(raw)` in `try/except OverflowError` and raises the existing metric-number `ValueError`; hidden tests placed in NEW separate file `tests/test_aisc_spec_validated_evidence_huge_int.py`.
- Targeted tests: tests/test_aisc_spec.py tests/test_aisc_specs.py tests/test_aisc_spec_main_errors.py tests/test_aisc_spec_validated_evidence_huge_int.py **60 passed** (46 prior + 14 hidden).
- Real-issue tally after v308: **139/286** (v307 139/285, v308 0/1 fail).

Artifacts: `data/cava_selfmaint_v308/results/`.
