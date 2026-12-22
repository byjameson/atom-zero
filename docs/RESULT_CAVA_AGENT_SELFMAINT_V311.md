# RESULT: Cava Agent self-maintenance gate v311 - 1/1 PASS

Status 2026-12-22: v311 **passed 1/1** in the bounded unattended session on Lium
RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded
to `http://127.0.0.1:18001/generate`). The model edit fixed the targeted defect
and all 14 hidden tests passed. The real reference fix is applied to
the product. No capability claim follows.

- Base commit: `55472fcd` (package commit `dd61c74a`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed, 8 passed; reference hidden 14 passed).
- Selector: `--replace-region src/atomzero/adapter_candidates.py:build_candidate:lines:140:146`. Contract: task `adapter_candidates_build_candidate_numeric_overflow`.
- Hidden tests: 14 collected tests in
  `data/cava_selfmaint_v311/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`, preflight
  `OK`; endpoint addendum recorded in prereg before run.
- Wall time: task 84.4 s; wall 112.9 s; model calls
  3, edit steps 1, `diff_lines: 13`,
  errors `['ValueError: edit produced no change']`.
- Trace: Model edit added `OverflowError` to the numeric conversion catch tuple (diff_lines 13); a cleanup edit produced no change (`ValueError: edit produced no change`) but all 14 hidden tests passed.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: `src/atomzero/adapter_candidates.py` `build_candidate` catches `(OverflowError, ValueError, TypeError)` around numeric conversion and raises `ValueError`; hidden tests placed in NEW separate file `tests/test_adapter_candidates_build_candidate_numeric_overflow.py`.
- Targeted tests: tests/test_adapter_candidates.py tests/test_adapter_candidates_metric_pair_validation.py tests/test_adapter_candidates_build_candidate_numeric_overflow.py **73 passed** (59 prior + 14 hidden).
- Real-issue tally after v311: **142/289** (v310 141/288, v311 1/1 pass).

Artifacts: `data/cava_selfmaint_v311/results/`.
