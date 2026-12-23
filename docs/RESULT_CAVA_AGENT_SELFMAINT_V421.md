# RESULT: Cava Agent self-maintenance gate v421 - 1/1 FAIL

Status 2026-12-24: v421 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). The model filtered on `hasattr(p, 'is_lora') and p.is_lora and p.requires_grad`, but LoRA parameters do not carry an `is_lora` attribute, so `lora_parameters` returned no parameters and the hidden tests failed (`ValueError: edit produced no change` was also recorded on an attempt). Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `b4d70ce5` (package commit `44f77b33`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/lora.py:lora_parameters:lines:422:422`.
  Contract: `lora_parameters()` must return only LoRA parameters (root/nested `LoRALinear` A/B, `LoRAMultiheadAttention` lora_A/B plus optional bias adapters); unfrozen non-LoRA parameters excluded and frozen LoRA selections/controls unchanged.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v421/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates31` / `swift-matrix-03` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 94.4 s; wall 115.0 s; model calls 3, edit steps 2, errors `["ValueError: edit produced no change"]`, diff_lines 13.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/lora.py` (`lora_parameters` selects names from `_lora_parameter_names(model)`); hidden tests placed in
  new separate file `tests/test_lora_parameters_non_lora_trainable.py`.
- Targeted tests: `tests/test_lora*.py`, `test_qkv_lora.py` **67 passed** (existing + 10 hidden).
- Real-issue tally after v421: **192/399**.

Artifacts: `data/cava_selfmaint_v421/results/`; session summary `tmp/unattended_v420_423.json` (stopped_reason `completed`, wall 488.3 s).
