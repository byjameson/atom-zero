# RESULT: Streamft audit round 46 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `ceaf187` (`streamft: audit 46 fixes (lora alpha overflow,
spiking ingest registry decode, disk quant index validation)`).

## Changes (explicit paths)

- `streamft/lora.py`: `adapter_geometry()` and `_meta_alpha()` add
  `OverflowError` to the `int(raw)` conversion except tuple, so non-finite
  alpha metadata (`inf`/`-inf`, e.g. JSON `1e400`) falls back to rank/default
  like other invalid alpha values instead of leaking `OverflowError`.
- `streamft/spiking_ingest.py`: `next_version()` and the sibling ingest
  registry read catch `(OSError, ValueError)` instead of
  `(OSError, json.JSONDecodeError)`, so invalid UTF-8
  (`UnicodeDecodeError`) and plain `ValueError` from `json.loads` on oversized
  integer literals are ignored like malformed registry JSON.
- `streamft/disk_quant_store.py`: `DiskQuantStore.__init__()` validates the
  sharded `model.safetensors.index.json`: read/parse errors become contextual
  `ValueError` naming the index, the root must be a JSON object, `weight_map`
  must be an object, `metadata` must be an object or null, and
  `metadata.total_size` must be a non-negative non-bool integer (missing/null
  metadata defaults to 0); shard path/filename validation is unchanged.
- New separate hidden test files (copied from temp `streamft_audit46`):
  `tests/test_streamft_audit46_lora_alpha_overflow.py` (11 tests),
  `tests/test_streamft_audit46_spiking_ingest_registry_decode.py` (11 tests),
  `tests/test_streamft_audit46_disk_quant_index_validation.py` (13 tests) -
  35 tests total.

## Verification

- Reference patches applied to `streamft_audit46/fixed` and then to parent
  `streamft/{lora,spiking_ingest,disk_quant_store}.py`; `py_compile` ok.
- Hidden tests base -> fixed mirror: 6 failed/5 passed -> 11 passed (lora),
  5 failed/6 passed -> 11 passed (spiking_ingest), 9 failed/4 passed -> 13
  passed (DiskQuantStore). Total base 20 failed/15 passed -> fixed **35 passed**.
- Probes on mirrors: 3/3 `DEFECT_PRESENT` on base -> 3/3 `FIXED` on fixed
  (lora inf/ninf OverflowError -> fallback; ingest invalid UTF-8/huge-int ->
  `v0003`; DiskQuantStore non-object/missing map/negative/bool total_size ->
  contextual ValueError).
- Fresh patch apply from base mirrors `fixed` exactly (28 streamft `.py` files
  equal; base vs fixed differs only in the 3 target modules; fixed SHA
  prefixes: lora `a988421de798a75a`, spiking_ingest `c0bbb3b0bee13975`,
  disk_quant_store `a54779b44f83a7ef`).
- Targeted existing tests on base and fixed mirrors: **287 passed** both
  (158 adapter/lora, 90 ingest/registry, 39 disk quant/store; ingest mirror
  needed parent `research/results/spiking_space_ingest.json` copied in).
- Parent hidden tests after integration: **35 passed in 13.87 s**.
- Full streamft suite on parent after integration: **1714 passed, 14 warnings
  in 260.91 s** (`streamft46_full.log` in parent repo) (1679 prior + 35 new).
  First full run had one flaky Windows `ConnectionAbortedError` in
  `tests/test_streamft_audit22_verify_server_request_validation.py::
  test_control_unknown_path_returns_404_without_verify`; that test passed
  standalone (9.01 s) and the clean rerun passed all 1714 tests.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
