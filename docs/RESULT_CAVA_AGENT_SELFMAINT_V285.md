# RESULT: Cava Agent self-maintenance gate v285 - 1/1 PASS

Status 2026-12-22: v285 **passed 1/1** in the bounded unattended session on the
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The single
model edit added `OverflowError` to `CitationGate.__init__`'s explicit
calibration catch tuple, and all 10 hidden tests passed on the first attempt
with no repair round. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `ccea9bc7` (package commit `1d45029c`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 5 passed,
  reference hidden 10 passed, selector resolved `(116, 121)` 6 lines, targeted
  `tests/test_citation_gate.py` 11 passed).
- Selector: `--replace-region
  src/atomzero/citation_gate.py:CitationGate.__init__:lines:116:121`. Contract:
  `CitationGate.__init__` must treat an explicit calibration object with
  integer thresholds too large to convert to float (e.g. valid JSON-derived
  `10**400`) as an invalid calibration and fall back to the env
  calibration/default profile exactly like other invalid explicit calibration
  shapes, remaining usable for probability/filter calls, while preserving valid
  explicit custom calibration and existing fallback/label behavior.
- Hidden tests: 10 collected tests in
  `data/cava_selfmaint_v285/hidden/test_t1.py` (huge-int x/y/mixed fallback,
  env fallback, usable gate; plus valid explicit custom, invalid-shape fallback,
  explicit-overrides-env, corrupt-env label, threshold/mode controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://blues-reach-citizen-namely.trycloudflare.com/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 93.2 s; wall 108.6 s; model calls 2, edit steps 1,
  `diff_lines: 13`, errors `[]`.
- Trace: baseline `5 failed, 5 passed`; plan; model edit returned the explicit
  calibration block with
  `except (ValueError, TypeError, OverflowError): calibration_data = None`;
  edit passed and hidden was `10 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: the reference fix applied to `src/atomzero/citation_gate.py`;
  hidden tests placed in NEW separate file
  `tests/test_citation_gate_calibration_overflow.py`; targeted
  `tests/test_citation_gate.py tests/test_citation_gate_calibration_overflow.py`
  **21 passed** (11 prior + 10 hidden).
- Real-issue tally after v285: **125/263** (v284 124/262, v285 1/1 pass).

Artifacts: `data/cava_selfmaint_v285/results/`.
