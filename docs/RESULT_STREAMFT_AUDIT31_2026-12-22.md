# RESULT: Streamft audit round 31 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit `441112b` - `streamft: explicit head_dim rotary fallback, grow
dim validation, synth arg validation`.

## Changes (explicit paths)

- `streamft/disk_quant_store.py`: `fix_rotary()` meta-device RoPE fallback now
  uses an explicit positive non-bool integer `head_dim` when present (like the
  fit geometry helpers), else derives `hidden_size // num_attention_heads`;
  malformed geometry raises a clean `ValueError` naming the field instead of
  silently ignoring `head_dim` or leaking `ZeroDivisionError`/`AttributeError`.
- `streamft/spiking_grow.py`: `grow_checkpoint()` validates `dim` as a positive
  non-bool integer before loading the checkpoint or writing output; shrinking
  is still rejected as a width error.
- `streamft/easy.py`: `synth_main()` rejects non-positive `--n`/`--seq` and
  non-finite or non-positive `--temperature` via `ap.error` before model
  loading, generation, or writing output.
- New separate hidden test files:
  `tests/test_streamft_audit31_rotary_fallback_explicit_head_dim.py` (13),
  `tests/test_streamft_audit31_grow_checkpoint_dim_validation.py` (11),
  `tests/test_streamft_audit31_synth_main_arg_validation.py` (15) - 39 tests
  copied from temp `streamft_audit31`.

## Verification

- Temp mirror (`integrate_streamft31`, copies of parent `streamft/*.py` +
  `pyproject.toml` + all existing streamft tests, all 3 reference patches
  applied via `--repo`, anchors 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **39 passed** in 7.76 s; all
  `tests/test_streamft*.py` **1188 passed, 14 warnings** in 112.63 s
  (1149 prior + 39 new).
- Audit evidence: base->fixed hidden counts 10f/3p->13p (rotary fallback),
  6f/5p->11p (grow dim validation), 11f/4p->15p (synth arg validation);
  targeted 28/67/41 passed on base/fixed mirrors; fixed mirror full existing
  suite 1149 passed; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
