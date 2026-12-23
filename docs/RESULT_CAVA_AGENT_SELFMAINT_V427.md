# RESULT: Cava Agent self-maintenance gate v427 - 1/1 FAIL

Status 2026-12-24: v427 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model extended the `elif directions.shape[1]` check with `not isinstance`/`dim() != 2`, but did not move validation before the one-row early return, so malformed directions with one-row `z` still returned `0.0` and hidden tests failed (one edit attempt also recorded `ValueError: edit produced no change`). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `471eec0e` (package commit `9b70bdae`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/jepa.py:sigreg:lines:249:254`.
  Contract: malformed directions (non-tensor, wrong rank, wrong width) must raise `ValueError('directions must be (M, dim)')` even for one-row `z`; valid 2-D directions, one-row valid/no-directions zero return, non-2D z rejection and deterministic scores stay unchanged.
- Hidden tests: 12 collected tests in `data/cava_selfmaint_v427/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates32` / `noble-raven-b6` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 134.9 s; wall 160.6 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 13.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/jepa.py` (`sigreg` validates non-tensor/dim/width before the one-row early return); hidden tests placed in
  new separate file `tests/test_jepa_sigreg_directions_shape_validation.py`.
- Targeted tests: `tests/test_jepa*.py` (relevant 8 files + hidden) **107 passed** (existing + 12 hidden).
- Real-issue tally after v427: **193/405**.

Artifacts: `data/cava_selfmaint_v427/results/`; session summary `tmp/unattended_v424_427.json` (stopped_reason `too-many-failures`, wall 496.6 s).
