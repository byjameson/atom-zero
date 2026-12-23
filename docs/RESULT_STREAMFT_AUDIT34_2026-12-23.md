# RESULT: Streamft audit round 34 integration (2026-12-23)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `c9092d8` (`streamft: audit 34 fixes ...`).

## Changes (explicit paths)

- `streamft/adapter.py`: `_dequantize` missing `"group"` fallback now derives
  the group width from unpacked code length divided by number of scales
  (`code.numel() // max(scale.numel(), 1)`) instead of `scale.numel()`;
  explicit `"group"` metadata is unchanged. Fixes multi-group stripped/legacy
  8/4/2-bit adapter dequantization crashes.
- `streamft/easy.py`: `parse_pair` skips decoded JSON dicts that carry neither
  `"instruction"` nor `"response"`, continuing the scan to the first pair-like
  dict; a selected pair with invalid fields is still rejected as before.
- `streamft/spiking.py`: `SpikingLM.step` guards all slot appends with
  `len(state["slot_v"]) < self.config.slots` (including factorized
  `slot_kc`/`slot_ko` and learned-boundary paths), so configured slot capacity
  is enforced while resets/new_stmt bookkeeping stay unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit34_adapter_dequantize_missing_group_fallback.py` (8),
  `tests/test_streamft_audit34_easy_parse_pair_skips_unrelated_leading_dict.py` (12),
  `tests/test_streamft_audit34_spiking_step_slots_capacity.py` (10) - 30 tests
  copied from temp `streamft_audit34`.

## Verification

- Temp mirror (`integrate_streamft34`, copies of parent `streamft/*.py` +
  metadata, all 3 reference patches applied via `--repo`, anchors 1): applied
  cleanly, `py_compile` ok, resulting hashes match fixed mirror.
- Parent repo new hidden files **30 passed** in 12.56 s; all 118
  `tests/test_streamft*.py` **1285 passed, 14 warnings** in 156.72 s
  (1255 prior + 30 new).
- Audit evidence: base->fixed hidden counts 6f/2p->8p (adapter missing group),
  7f/5p->12p (easy.parse_pair unrelated dict), 8f/2p->10p (SpikingLM slot
  capacity); targeted existing tests 174 passed on base and fixed mirrors;
  fixed mirror full existing suite 1255 passed; fresh patch apply ok; probes
  captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
