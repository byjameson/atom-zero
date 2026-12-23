# lora_state_dict root LoRALinear A/B keys

In `src/atomzero/lora.py`, `lora_state_dict()` only matches keys ending in `.A`/`.B` or lora_A/B/bias, so a root `LoRALinear` whose state dict keys are exactly `A`/`B` returns an empty dict.

`lora_state_dict()` must include root `A`/`B` keys as detached CPU tensors while preserving nested `.A`/`.B`, QKV lora_A/B/bias keys and plain-model empty output.
