# RESULT: Cava Agent self-maintenance gate v418 - 1/1 FAIL

Status 2026-12-23: v418 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both recorded edit attempts reported `ValueError: empty region block`; the resulting diff applied `torch.isfinite(demand_zero)` on Python floats and a duplicated raise, so the final hidden run failed 7/10 (3 passed: 7 failed, TypeError input must be Tensor) and the gate failed. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `abdbfd72` (package commit `ec9482b1`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jepa.py:sadl_supply:lines:411:411`.
  Contract: non-finite `demand_zero` (NaN/+inf, scalar or tensor) must raise `ValueError('demand_zero must be positive')`; zero/negative values still raise, valid positive scalar/tensor values return a finite loss, and gradients to hidden stay finite.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v418/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates30` / `brave-orbit-c0` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 129.0 s; wall 154.3 s; model calls 4, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 16.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jepa.py` (`not bool(torch.isfinite(zero_value)) or float(zero_value) <= 0`); hidden tests placed in
  new separate file `tests/test_jepa_sadl_supply_nan_demand_zero.py`.
- Targeted tests: `tests/test_jepa*.py` (7 relevant files), `test_jepa_sadl*.py` **95 passed** (existing + 10 hidden).
- Real-issue tally after v418: **191/396**.

Artifacts: `data/cava_selfmaint_v418/results/`; session summary `tmp/unattended_v416_419.json` (stopped_reason `completed`, wall 500.1 s).
