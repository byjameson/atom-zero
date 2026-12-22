# RESULT: Streamft audit round 15 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: load legacy checkpoints weights_only, validate
sampler bounds, harden fit model_math`.

## Changes (explicit paths)

- `streamft/spiking.py`: legacy `model.pt` branch of `load_checkpoint()` now
  uses `torch.load(..., weights_only=True)` (restricted unpickler) so untrusted
  checkpoint files cannot execute pickled callables; safetensors branch and
  valid legacy payloads (dict/list/tuple/tensors) unchanged.
- `streamft/data.py`: `TrainSampler.__init__` validates `seq_len` and
  `TrainSampler.batch` validates `batch_size` via existing `_window_bound`
  (positive non-bool int; TypeError for bool/non-int, ValueError for <=0),
  matching other window samplers; valid minimal/last-start windows unchanged.
- `streamft/fit.py`: `model_math()` raises its documented
  `SystemExit("config.json has no hidden_size / num_hidden_layers")` before
  optional defaults, and treats `None`/`0` optional fields with safe defaults
  (`vocab_size -> 0`, `num_attention_heads -> 1`,
  `num_key_value_heads -> heads`, `intermediate_size -> 4*h`), avoiding
  TypeError/ZeroDivisionError on malformed configs while keeping valid math
  unchanged.
- `tests/test_streamft_audit15_spiking_checkpoint_pickle.py` (10 tests),
  `tests/test_streamft_audit15_train_sampler_bounds.py` (12 tests),
  `tests/test_streamft_audit15_fit_model_math.py` (12 tests): 34 hidden
  regression tests copied from temp `streamft_audit15` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft15`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, py_compile ok.
- Parent repo new hidden files **34 passed**; all `tests/test_streamft*.py`
  **577 passed** (543 prior + 34 new, 14 warnings) in 70.8 s.
- Temp audit evidence: individual base->fixed hidden counts 4f/6p -> 10p
  (weights_only), 8f/4p -> 12p (sampler bounds), 8f/4p -> 12p (model_math);
  existing full streamft suite 543 passed on base and integrated mirror;
  targeted 15/47/27 passed; probes captured before/after (pickle marker created
  vs UnpicklingError/marker absent; invalid seq_len/batch_size errors;
  empty/missing config SystemExit vs TypeError/ZeroDivisionError).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
