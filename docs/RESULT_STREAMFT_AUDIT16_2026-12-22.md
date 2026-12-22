# RESULT: Streamft audit round 16 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: weights_only optimizer resume, validate checkpoint
adapter mapping, mixture window bounds`.

## Changes (explicit paths)

- `streamft/spiking_cli.py`: `train_cmd()` resume branch now loads
  `optimizer.pt` with `torch.load(..., weights_only=True)` (restricted
  unpickler), preventing arbitrary pickled callable execution from untrusted
  optimizer checkpoints while preserving valid `state_dict()` resume.
- `streamft/checkpoint.py`: `load_checkpoint()` requires the embedded `adapter`
  value to be a non-empty dict (`isinstance(adapter, dict) and adapter`),
  matching `inspect_checkpoint()`; malformed non-mapping adapters raise a clean
  `ValueError(f"{state_path}: checkpoint has no adapter tensors")` before
  `load_resume()`/`adapter_geometry()` can leak `AttributeError`.
- `streamft/spiking_ingest.py`: `MixtureWindows.__init__` validates `seq` and
  `batch` as positive non-bool ints (TypeError for bool/non-int, ValueError for
  <=0) before shard-length checks, matching sibling samplers; valid replay
  sampling and short-shard errors unchanged.
- `tests/test_streamft_audit16_cli_optimizer_pickle.py` (10 tests),
  `tests/test_streamft_audit16_checkpoint_adapter_mapping.py` (14 tests),
  `tests/test_streamft_audit16_ingest_mixture_bounds.py` (12 tests): 36 hidden
  regression tests copied from temp `streamft_audit16` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft16`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, py_compile ok.
- Parent repo new hidden files **36 passed**; all `tests/test_streamft*.py`
  **613 passed** (577 prior + 36 new, 14 warnings) in 73.2 s.
- Temp audit evidence: individual base->fixed hidden counts 5f/5p -> 10p
  (optimizer pickle), 7f/7p -> 14p (non-mapping adapter), 8f/4p -> 12p (mixture
  bounds); existing full streamft suite 577 passed on base and integrated
  mirror; targeted 54/62/46 passed; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
