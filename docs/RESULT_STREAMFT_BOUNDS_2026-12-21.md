# RESULT: Streamft deterministic bounds/limits integration (2026-12-21)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `59ebb90` — `streamft: reject invalid chunk/loss_chunk and
negative/bool token limits`.

## Changes (explicit paths)

- `streamft/stream_train.py`: `_positive_int` helper; validate non-empty
  batch/sequence and positive integer `chunk` in
  `chunked_lm_loss_and_backward`; validate `loss_chunk` and `(B, T>=2)`
  sequence in `stream_eval_ce` (invalid bounds raise TypeError/ValueError
  instead of returning misleading `0.0` CE or raw range/None errors).
- `streamft/stream_quant_lora.py`: import `_positive_int`; validate masked
  chunked loss chunk/bounds before gradients.
- `streamft/spiking_cli.py`: `_nonnegative_limit` validation in `load_tokens`
  and on CLI `--max-tokens`/`--new-tokens` (bool/non-int -> TypeError, negative
  -> ValueError; argparse exit 2 for negative flags).
- `streamft/spiking_ingest.py`: same non-negative int validation in duplicate
  `load_tokens`.
- `streamft/evals.py`: `--limit < 0` rejected at argparse (`SystemExit(2)`).
- `tests/test_streamft_bounds_limits.py`: 23 hidden regression tests (17
  defect cases + 6 controls) integrated from temp `streamft_audit`.

## Verification

- Source audit (temp-only) probe: base hidden `17 failed, 6 passed`; fixed
  hidden `23 passed`.
- Parent repo after apply + test file: `tests/test_streamft_bounds_limits.py`
  **23 passed**; all 18 `tests/test_streamft*.py` files **126 passed** (103
  prior + 23 new); extra spiking regression
  `tests/test_spiking_ingest.py tests/test_spiking_product.py` **20 passed**.
- `streamft/tmp/` left untracked/unstaged; no unrelated parent files staged.
- No capability/ASI claim; this is maintenance correctness work.
