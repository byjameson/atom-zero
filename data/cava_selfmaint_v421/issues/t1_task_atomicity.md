# lora_parameters excludes non-LoRA trainables

In `src/atomzero/lora.py`, `lora_parameters()` returns every parameter with `requires_grad=True` instead of only LoRA A/B parameters, so unfrozen base `Linear`/extra layers are counted by `lora_parameters()` and `count_lora_params()`.

`lora_parameters()` must return only LoRA parameters (including root/nested `LoRALinear` A/B and `LoRAMultiheadAttention` lora_A/B plus optional bias adapters); unfrozen non-LoRA parameters are excluded and frozen LoRA selections/controls stay unchanged.
