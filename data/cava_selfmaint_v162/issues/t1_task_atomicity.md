# A tokenizer failure silently routes to the echo model

`RoutedModel.forward` in `src/atomzero/routed.py` wraps the tokenizer decode in
`try/except Exception` and sets `text = ""` on any error. An empty prompt routes
to the echo (benign chat) model, so a decode or id-shape failure silently
disables safety routing and sends the request to the least guarded path; the
exception is invisible to the caller.

Replace the selected decode block so a failure falls back to the base model -
the path that keeps the safety layer - instead of the echo model. The inner
`TypeError` fallback for tokenizers without `skip_special_tokens` must stay,
and normal prompts must route exactly as before.
