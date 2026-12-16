# merge_lora drops the QKV bias adapter when the attention has no bias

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
