# RESULT: Streamft audit round 30 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: export verified docs only, checkpoint config mapping
validation, generate prompt token bounds`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `export()` writes the ingest inbox for
  currently verified documents only and removes stale `doc_<digits>.txt/.json`
  files previously exported for documents that became rejected/contradicted/
  pending/deleted; unrelated files untouched.
- `streamft/checkpoint.py`: `load_checkpoint()` validates checkpoint `config`
  is a mapping or absent/None, raising clean `ValueError` naming config/mapping
  for truthy non-mappings instead of leaking `TypeError`/`ValueError` from
  `load_resume()`.
- `streamft/spiking.py`: `generate()` validates tokenizer prompt ids as
  non-bool ints in `[0, model.vocab)` after truncation with clean
  `TypeError`/`ValueError` before `init_state`/stepping instead of leaking
  `IndexError`/embedding errors.
- New separate hidden test files:
  `tests/test_streamft_audit30_knowledge_export_stale_docs.py` (12),
  `tests/test_streamft_audit30_checkpoint_config_mapping.py` (13),
  `tests/test_streamft_audit30_spiking_generate_token_bounds.py` (15) - 40
  tests copied from temp `streamft_audit30`.

## Verification

- Temp mirror (`integrate_streamft30`, copies of parent `streamft/*.py` +
  `pyproject.toml`, all 3 reference patches applied via `--repo`, anchors 1):
  applied cleanly, `py_compile` ok.
- Parent repo new hidden files **40 passed**; all `tests/test_streamft*.py`
  **1149 passed, 14 warnings** (1109 prior + 40 new) in 102.9 s.
- Audit evidence: base->fixed hidden counts 7f/5p->12p (export stale docs),
  9f/4p->13p (checkpoint config mapping), 10f/5p->15p (generate token bounds);
  targeted 93/147/69 passed on base/fixed mirrors; full existing suite 1109
  passed on fixed mirror; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
