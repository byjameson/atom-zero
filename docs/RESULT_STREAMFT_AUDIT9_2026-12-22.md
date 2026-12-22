# RESULT: Streamft audit round 9 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: block redirect SSRF, handle all-masked SFT batch,
require explicit lm resume seq`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `fetch_url` now opens via a
  `_SafeRedirectHandler(urllib.HTTPRedirectHandler)` whose `redirect_request`
  validates every redirect target with `_public_url(newurl)` and raises
  `ValueError` before following (blocks 301/302/multi-hop redirects to
  private/local hosts SSRF bypass); initial URL check and body read cap
  unchanged.
- `streamft/stream_quant_lora.py`: `StreamingQuantLoRATrainer.backward` handles
  fully masked SFT batches when `chunked_lm_loss_and_backward_masked` returns
  zero and leaves `z.grad is None`: returns zero loss, zeroed gradient clones
  for every trainable parameter and current peak memory instead of calling
  `z_g.backward(None)` (RuntimeError); partial/unmasked paths unchanged.
- `streamft/lm_resume.py`: `validate_lm_resume` requires an explicit non-bool
  integer `config["seq"]` (`raw_seq = config.get("seq")`; bool/non-int raises
  `ValueError("checkpoint has no usable seq: ...")`), stopping missing seq
  from falling back to the requested `seq` and stopping bool/string/float
  coercion.
- `tests/test_streamft_audit9_masked_sft.py` (7 tests),
  `tests/test_streamft_audit9_redirect_ssrf.py` (9 tests),
  `tests/test_streamft_audit9_lm_resume_seq.py` (13 tests): 29 hidden
  regression tests copied from temp `streamft_audit9` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft9`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`): all patches applied cleanly, py_compile ok.
- Parent repo new hidden files **29 passed** in 16.9 s; all
  `tests/test_streamft*.py` **376 passed** (347 prior + 29 new, 14 warnings)
  in 54.7 s.
- Temp audit evidence: individual base->fixed hidden counts 4f/5p -> 9p
  (redirect), 4f/3p -> 7p (masked SFT), 7f/6p -> 13p (lm resume); prior
  streamft tests 347 passed on each fixed mirror; probes captured before/after
  (redirect fetched secret marker vs ValueError; masked batch RuntimeError vs
  zero loss unchanged params; missing/bool/string/float seq accepted vs
  rejected).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
