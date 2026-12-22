# RESULT: Streamft audit round 32 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit: `streamft: refresh knowledge source trust on re-add, sidecar
alpha mismatch, malformed adapter state` (parent HEAD after `441112b`).

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `add_doc()` refreshes the existing
  `sources` row (`url`, `trust`, `fetched_at`) for the `(domain, sha256)`
  source after `INSERT OR IGNORE`, so re-adding the same text with a changed
  source/trust takes effect (untrusted->official verifies, official->untrusted
  stops auto-verifying, updated URL is exported) instead of silently keeping
  the first row's metadata.
- `streamft/checkpoint.py`: `inspect_checkpoint()` now treats a positive
  sidecar `adapter_config.json` alpha that differs from embedded
  `trainer_state.pt` alpha (or a sidecar missing alpha) as a mismatch warning
  instead of silently passing, since serve/merge read the sidecar strength.
- `streamft/merge.py`: `load_merge_adapter()` validates all state keys are
  strings and every `.A`/`.B` tensor value is a 2-D tensor, raising clean
  `SystemExit` errors instead of leaking `AttributeError`/`ValueError` later in
  merge.
- New separate hidden test files:
  `tests/test_streamft_audit32_knowledge_source_trust_collision.py` (8),
  `tests/test_streamft_audit32_checkpoint_sidecar_alpha_mismatch.py` (11),
  `tests/test_streamft_audit32_merge_adapter_malformed_state.py` (12) - 31
  tests copied from temp `streamft_audit32`.

## Verification

- Temp mirror (`integrate_streamft32`, copies of parent `streamft/*.py` +
  metadata + existing streamft tests, all 3 reference patches applied via
  `--repo`, anchors 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **31 passed** in 15.67 s; all
  `tests/test_streamft*.py` **1219 passed, 14 warnings** in 121.36 s
  (1188 prior + 31 new).
- Audit evidence: base->fixed hidden counts 5f/3p->8p (source trust
  refresh), 6f/5p->11p (sidecar alpha mismatch), 8f/4p->12p (malformed
  adapter state); targeted 142 passed on base and fixed mirrors; fixed mirror
  full existing suite 1188 passed; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
