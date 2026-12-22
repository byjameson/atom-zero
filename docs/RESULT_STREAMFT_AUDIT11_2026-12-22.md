# RESULT: Streamft audit round 11 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: handle non-mapping base config, unknown RAM
autotune, stale spiking mem attention`.

## Changes (explicit paths)

- `streamft/checkpoint.py`: `inspect_checkpoint` builds `report["base_geometry"]`
  only when `isinstance(base_cfg, dict)`; non-mapping base `config.json` values
  (list/string/null/int/bool) now still call `_base_geometry_problems` and yield
  a JSON-friendly `ok=False` report with a `"base geometry"` error and
  `base_geometry=None` instead of leaking `AttributeError` from `base_cfg.get`.
- `streamft/autotune.py`: `plan_for` checks `ram_avail is not None` in the
  RAM-fit condition and formats `"RAM availability unknown"` when host RAM
  probing returns `(None, None)`; chooses conservative `disk-stream` without
  formatting `None`, while numeric RAM cases and notes unchanged.
- `streamft/spiking.py`: `SpikingLM.forward` resets `last_mem_attn = None` and
  `_mem_attn = None` at the start of each call alongside existing per-call
  diagnostics, so a no-read forward no longer leaks stale attention from an
  earlier call; a read within the current call remains available at forward
  end.
- `tests/test_streamft_audit11_inspect_base_config.py` (12 tests),
  `tests/test_streamft_audit11_autotune_ram_none.py` (11 tests),
  `tests/test_streamft_audit11_spiking_stale_mem_attn.py` (12 tests): 35 hidden
  regression tests copied from temp `streamft_audit11` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft11`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): all applied cleanly, py_compile ok.
- Parent repo new hidden files **35 passed**; all `tests/test_streamft*.py`
  **441 passed** (406 prior + 35 new, 14 warnings) in 59.7 s.
- Temp audit evidence: individual base->fixed hidden counts 8f/4p -> 12p
  (inspect non-mapping base), 7f/4p -> 11p (autotune RAM None), 6f/6p -> 12p
  (stale spiking mem attention); existing full streamft suite 406 passed on
  base and each fixed mirror; extra spiking tests 23 passed; probes captured
  before/after (AttributeError vs report; NoneType format TypeError vs
  disk-stream; stale attention vs None).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
