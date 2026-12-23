# Pre-registration: Cava Agent self-maintenance gate v421

Frozen 2026-12-23, before the v421 hidden test package is committed and before
any run. v1-v419 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-65 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b4d70ce5`.
- Selector: `--replace-region src/atomzero/lora.py:lora_parameters:lines:422:422`.
- Hidden tests (10 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_lora_parameters_non_lora_trainable_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### lora_parameters excludes non-LoRA trainables

In `src/atomzero/lora.py`, `lora_parameters()` returns every parameter with `requires_grad=True` instead of only LoRA A/B parameters, so unfrozen base `Linear`/extra layers are counted by `lora_parameters()` and `count_lora_params()`. `lora_parameters()` must return only LoRA parameters (including root/nested `LoRALinear` A/B and `LoRAMultiheadAttention` lora_A/B plus optional bias adapters); unfrozen non-LoRA parameters are excluded and frozen LoRA selections/controls stay unchanged.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
