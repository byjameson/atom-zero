# RESULT: Streamft audit round 20 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: validate checkpoint scaling before mutation, numeric
claim conflicts, atomic watch state`.

## Changes (explicit paths)

- `streamft/checkpoint.py`: `apply_checkpoint_adapter()` validates the loaded
  embedded adapter's alpha/rank scaling against the model before mutating any
  model parameters; a rejected scaling mismatch raises `ValueError` leaving the
  model unchanged.
- `streamft/spiking_knowledge.py`: `claim_conflict()` compares numeric claim
  values numerically (e.g. `10` vs `10.0` are equal, not conflicting) while
  preserving string/non-numeric conflict semantics.
- `streamft/spiking_watch.py`: `save_state()` writes to a sibling temp file and
  atomically replaces `watch_state.json`, cleaning up the temp file on failure,
  so a crash/interrupt cannot leave a truncated state file.
- New separate hidden test files:
  `tests/test_streamft_audit20_checkpoint_scaling_mutation.py` (13),
  `tests/test_streamft_audit20_knowledge_numeric_conflict.py` (14),
  `tests/test_streamft_audit20_watch_state_atomicity.py` (10) - 37 tests copied
  from temp `streamft_audit20`.

## Verification

- Combined temp integration mirror (`integrate_streamft20`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **37 passed**; all `tests/test_streamft*.py`
  **761 passed, 14 warnings** (724 prior + 37 new) in 79.7 s.
- Audit evidence: base->fixed hidden counts 6f/7p->13p (checkpoint scaling),
  7f/7p->14p (numeric claim conflict), 5f/5p->10p (watch state atomicity);
  targeted 104/52/81 passed on base and fixed mirrors; full existing suite 724
  passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
