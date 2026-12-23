# RESULT: Streamft audit round 45 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `17b665b` (`streamft: audit 45 fixes (spiking watch state decode,
disk head_dim overflow, checkpoint sidecar decode)`).

## Changes (explicit paths)

- `streamft/spiking_watch.py`: `load_state()` catches `(OSError, ValueError)`
  around reading/parsing the watch state file, so invalid UTF-8
  (`UnicodeDecodeError`) and plain `ValueError` from `json.loads` on oversized
  integer literals become the contextual `ValueError("could not read watch
  state ...")` used for other malformed state files.
- `streamft/disk_quant_store.py`: `_head_dim()` adds `OverflowError` to the
  `int(raw)` conversion except tuple, so non-finite `head_dim` values
  (`inf`/`-inf`, e.g. JSON `1e400`) raise the clean
  `ValueError("head_dim must be a positive integer, got ...")` instead of
  leaking `OverflowError`.
- `streamft/checkpoint.py`: `inspect_checkpoint()` catches `(OSError, ValueError)`
  around reading/parsing the sibling `adapter_config.json`, so invalid UTF-8
  and oversized-int JSON become an `adapter_config.json: could not read`
  warning in the returned report instead of escaping `inspect_checkpoint()`
  (preserving the never-raise contract).
- New separate hidden test files (copied from temp `streamft_audit45`):
  `tests/test_streamft_audit45_spiking_watch_state_decode.py` (12 tests),
  `tests/test_streamft_audit45_disk_quant_head_dim_overflow.py` (11 tests),
  `tests/test_streamft_audit45_checkpoint_sidecar_decode.py` (11 tests) -
  34 tests total.

## Verification

- Reference patches applied to `streamft_audit45/fixed` and then to parent
  `streamft/{spiking_watch,disk_quant_store,checkpoint}.py`; `py_compile` ok.
- Hidden tests base -> fixed mirror: 6 failed/6 passed -> 12 passed
  (spiking_watch), 5 failed/6 passed -> 11 passed (disk_quant_store),
  6 failed/5 passed -> 11 passed (checkpoint). Total base 17 failed/17 passed
  -> fixed **34 passed**.
- Probes on mirrors: 3/3 `DEFECT_PRESENT` on base -> 3/3 `FIXED` on fixed
  (watch state raw decode/parse errors -> contextual ValueError; `head_dim=inf`
  OverflowError -> ValueError; invalid/huge-int sidecar raw UnicodeDecodeError/
  ValueError -> warning with `ok=True` report).
- Fresh patch apply from base mirrors `fixed` exactly (28 streamft `.py` files
  equal; base vs fixed differs only in the 3 target modules).
- Targeted existing tests on base and fixed mirrors: **282 passed** both
  (42 watch, 56 disk-quant/head-dim, 198 checkpoint groups; 14 warnings).
- Parent hidden tests after integration: **34 passed in 11.67 s**.
- Full streamft suite on parent after integration: **1679 passed, 14 warnings
  in 206.56 s** (`streamft45_full.log` in parent repo) (1645 prior + 34 new).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
