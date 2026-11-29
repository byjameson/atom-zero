# Mixture-of-adapters branch

Status: **prototype only, not wired into the product and not on the main line.**

## Why

The MoE ablation (`research/moe_layer.py`) routes a token's FFN between full
feed-forward experts. That adds parameters and a second kind of FFN. A cheaper
alternative is to keep one shared backbone and route between low-rank
adapters: the base weights stay static, the router learns which small delta to
apply, and the extra capacity is a few MB instead of a full expert.

## Prototype

`research/mixture_of_adapters.py`:

- `LoRAExpert`: `y = B(A(x)) * alpha / r`, B initialised to zero so the branch
  starts as a no-op.
- `MixtureOfAdapters`: a linear router over the hidden state, top-k softmax
  weights, exact per-token gather over the selected experts, and an optional
  Switch-style load-balancing auxiliary loss.
- Works on `[..., dim]` tensors, so it can be attached to any projection in
  `TransformerLM` later.

## Tests

`tests/test_mixture_of_adapters.py` (7 passed on CPU):

- output shape and finite aux loss;
- zero output at initialisation (B=0);
- non-zero expert changes the output;
- gradients reach the router and expert B;
- `balance=0` disables the auxiliary loss;
- invalid `top_k` is rejected;
- the LoRA scale is `alpha / r`.

## Guardrails

- This branch must stay a **separate ablation**; it never changes the product
  default without a full gate.
- Compare against dense and MoE at the same parameter/token budget before any
  product wiring.
- The 63M 3.2 candidate is already rejected on topic drift; this branch is for
  the next from-scratch cycle, not a rescue of that candidate.

## Next

1. Attach the router to the 150M base's attention output (one projection
   first) and train a 200M-token ablation.
2. Measure val loss, tokens/s, VRAM and router entropy against dense.
3. If it wins at equal compute, open a product branch; otherwise record the
   negative and keep it in `research/`.
