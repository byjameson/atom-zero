# RESULT: Cava Agent self-maintenance gate v429 - 1/1 FAIL

Status 2026-12-24: v429 **failed 0/1** in the bounded unattended session on Lium RTX 4090 (same Qwen2.5-Coder-14B-Instruct 4-bit nf4 server, SSH port-forwarded). Both edit attempts were rejected with `ValueError: empty region block`; the final diff was empty, leaving the base hidden failures in place. Recorded honestly; task consumed, never reused. The reference fix is still applied to the product.

- Base commit: `17635e4a` (package commit `8bd6ebfd`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden failed, reference hidden passed).
- Selector: `--replace-region src/atomzero/lora.py:lora_state_dict:lines:427:430`.
  Contract: `lora_state_dict()` must include root `A`/`B` keys as detached CPU tensors while preserving nested `.A`/`.B`, QKV lora_A/B/bias keys and plain-model empty output.
- Hidden tests: 10 collected tests in `data/cava_selfmaint_v429/hidden/test_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 (`kaggle/cava_14b_server.py`)
  on Lium pod `atomzero-gates33` / `lunar-fox-53` (RTX 4090), SSH-forwarded
  `http://127.0.0.1:18001/generate`, `ATOMZERO_MODEL_TIMEOUT=120`; endpoint
  addendum recorded in prereg before run.
- Wall time: task 126.5 s; wall 162.8 s; model calls 3, edit steps 2, errors `["ValueError: empty region block", "ValueError: empty region block"]`, diff_lines 0.
- Decision: record **1/1 FAIL**; task consumed; no task reuse.
- Product fix: reference fix applied to `src/atomzero/lora.py` (`lora_state_dict` includes exact `A`/`B` keys); hidden tests placed in
  new separate file `tests/test_lora_state_dict_root_lora_linear.py`.
- Targeted tests: `tests/test_lora*.py`, `test_qkv_lora.py` **77 passed** (existing + 10 hidden).
- Real-issue tally after v429: **193/407**.

Artifacts: `data/cava_selfmaint_v429/results/`; session summary `tmp/unattended_v428_431.json` (stopped_reason `too-many-failures`, wall 512.2 s).
