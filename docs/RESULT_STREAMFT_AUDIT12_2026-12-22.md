# RESULT: Streamft audit round 12 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: preserve eval rows, unique watch archive names,
validate adapter sidecar/state mappings`.

## Changes (explicit paths)

- `streamft/evals.py`: `main()` derives the summary path from the basename of
  `--out` in the same directory (`<stem>_summary.json` for lowercase `.jsonl`,
  `<name>_summary.json` otherwise) instead of string-replacing `.jsonl`
  globally; non-`.jsonl` outputs no longer get overwritten by the summary, and
  a `.jsonl` parent-directory component is no longer rewritten to a missing
  path.
- `streamft/spiking_watch.py`: `_move()` loops an incrementing counter after
  the hash-suffixed fallback until a fresh destination name is free, so
  repeated duplicate/processed/rejected/failed uploads never overwrite existing
  archive files.
- `streamft/adapter.py`: `load_adapter_with_config()` accepts only dict sidecar
  `adapter_config.json` (non-mapping sidecar ignored like malformed JSON),
  rejects truthy non-dict embedded metadata and non-dict adapter state with
  `ValueError`, preserving dict sidecar merge and valid returns.
- `tests/test_streamft_audit12_evals_out_rows.py` (9 tests),
  `tests/test_streamft_audit12_watch_move_archive.py` (8 tests),
  `tests/test_streamft_audit12_adapter_sidecar.py` (15 tests): 32 hidden
  regression tests copied from temp `streamft_audit12` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft12`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): all applied cleanly, py_compile ok.
- Parent repo new hidden files **32 passed**; all `tests/test_streamft*.py`
  **473 passed** (441 prior + 32 new, 14 warnings) in 58.8 s.
- Temp audit evidence: individual base->fixed hidden counts 6f/3p -> 9p (evals
  out), 4f/4p -> 8p (watch move), 9f/6p -> 15p (adapter sidecar); existing full
  streamft suite 441 passed on base and combined fixed mirror; probes captured
  before/after (rows overwritten vs preserved; fallback overwritten vs unique
  suffix; non-dict meta vs dict / ValueError).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
