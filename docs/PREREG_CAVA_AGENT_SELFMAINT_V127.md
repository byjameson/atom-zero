# Pre-registration: Cava Agent self-maintenance gate v127

Frozen 2026-12-16, before the v127 hidden test package is committed and
before any run. v1-v126 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/lora.py:merge_lora:find:module.base.in_proj_bias.add_(`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### merge_lora drops the QKV bias adapter when the attention has no bias

`merge_lora` in `src/atomzero/lora.py` folds the low-rank tensors of
`LoRAMultiheadAttention` into the base module and then zeroes the adapter. For
the optional bias adapter (`adapt_bias=True`) it only adds the learned delta
when `module.base.in_proj_bias` already exists. An `nn.MultiheadAttention`
created with `bias=False` has `in_proj_bias = None`, so the delta is silently
discarded: the merged model's outputs change even though merging is supposed
to be exact, and the adapter tensors are lost.

Replace the selected `if module.base.in_proj_bias is not None:` statement so
the bias delta is preserved in both cases: when the base has no bias
parameter, create it from the delta before zeroing the adapter; otherwise keep
the existing in-place addition. The base attention with a bias must keep its
current behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
