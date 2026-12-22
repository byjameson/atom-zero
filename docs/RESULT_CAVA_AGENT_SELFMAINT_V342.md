# RESULT: Cava Agent self-maintenance gate v342 - 1/1 PASS

Status 2026-12-23: v342 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The single model edit fixed the targeted
defect and all 15 hidden tests passed on the first attempt with no repair
round. The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `57cdb997` (package commit `bdc0656e`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed, 10 passed;
  reference hidden 15 passed).
- Selector: `--replace-region src/atomzero/citation_gate.py:CitationGate.probability:lines:147:152`.
  Contract: task `citation_gate_probability_huge_int_overflow`.
- Hidden tests: 15 collected tests in
  `data/cava_selfmaint_v342/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates11` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 46.5 s; wall 63.7 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: model edit added `OverflowError` handling around score float
  conversion/fallback (diff_lines 13); all 15 hidden tests passed on first
  attempt.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/citation_gate.py`;
  hidden tests placed in NEW separate file
  `tests/test_citation_gate_probability_huge_int_overflow.py`.
- Targeted tests: `tests/test_citation_gate.py
  tests/test_citation_gate_calibration_overflow.py
  tests/test_citation_gate_env_calibration_overflow.py
  tests/test_citation_gate_threshold_overflow.py
  tests/test_citation_gate_probability_huge_int_overflow.py` **60 passed**
  (45 prior + 15 hidden).
- Real-issue tally after v342: **156/320** (v341 155/319, v342 1/1 pass).

Artifacts: `data/cava_selfmaint_v342/results/`.
