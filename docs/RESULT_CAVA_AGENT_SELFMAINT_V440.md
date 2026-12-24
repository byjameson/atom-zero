# RESULT: Cava Agent self-maintenance gate v440 - 1/1 PASS

Status 2026-12-24: v440 **passed 1/1** in the bounded unattended session on Lium RTX 4090 (`atomzero-gates36`, same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH-forwarded). The model edit matched the intended fix (multiplying a non-finite feature by 0.0 via `math.isfinite`) and all 13 hidden tests passed. Recorded honestly; task consumed, never reused. The reference fix is applied to the product.

- Base commit: `617d09df` (package commit `5b9cd092`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/answerability.py:AnswerabilityGate.probability:lines:400:404`.
  Contract: `probability()` must treat non-finite features as 0.0 so NaN/+/-inf embeddings match the zero-embedding baseline and enforce mode still refuses below threshold; finite features, missing scores, mode off, calibration and thresholds stay unchanged.
- Hidden tests: 13 collected tests in `data/cava_selfmaint_v440/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates36` / `zesty-lion-a8` (RTX 4090), SSH
  port-forward `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`;
  endpoint addendum recorded in prereg before run.
- Wall time: task 79.5 s; model calls 2, edit steps 1, errors `[]`, diff_lines 13.
- Model diff: `coefficient * features[name]` -> `coefficient * (features[name] if math.isfinite(features[name]) else 0.0)`.
- Decision: record **1/1 PASS**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/answerability.py`; hidden tests placed in
  new separate file `tests/test_answerability_probability_nonfinite_feature.py`.
- Targeted tests: answerability pattern group (10 files including 13 hidden) **117 passed**.
- Real-issue tally after v440: **198/415**.

Artifacts: `data/cava_selfmaint_v440/results/`; session summary `tmp/unattended_v440_443.json`.
