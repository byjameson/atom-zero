# RESULT: Streamft audit round 17 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: validate SFT rows, wrapped adapter metadata
mappings, apply_adapter_state before mutation`.

## Changes (explicit paths)

- `streamft/cli.py`: `_format_messages(row)` rejects non-dict SFT rows with a
  clean `ValueError` so `sft_schedule()` counts them as `invalid_row` instead
  of aborting with `AttributeError`.
- `streamft/adapter.py`: wrapped `{"lora": ...}` `load_adapter()` branch
  requires embedded `meta`/`config` to be dicts or `None`; truthy non-mappings
  and pair-list coercions now raise `ValueError` naming metadata/config mapping.
- `streamft/lora.py`: `apply_adapter_state()` validates state mapping/keys/
  tensor types/ranks and expected `.A/.B` names and shapes before mutating the
  model; mismatches raise `ValueError` with the model unchanged (no partial
  LoRA wrapping or forward-output change).
- New separate hidden test files:
  `tests/test_streamft_audit17_sft_nonmapping_row.py` (12),
  `tests/test_streamft_audit17_adapter_meta_mapping.py` (15),
  `tests/test_streamft_audit17_apply_adapter_state_validation.py` (11) - 38
  tests copied from temp `streamft_audit17`.

## Verification

- Combined temp integration mirror (`integrate_streamft17`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **38 passed**; all `tests/test_streamft*.py`
  **651 passed, 14 warnings** (613 prior + 38 new) in 79.3 s.
- Audit evidence: base->fixed hidden counts 7f/5p->12p (SFT row), 8f/7p->15p
  (wrapped adapter metadata/config), 8f/3p->11p (apply_adapter_state);
  targeted 48/49/39 tests passed on base and fixed mirrors; full existing
  suite 613 passed on base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
