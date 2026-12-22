# RESULT: Streamft audit round 24 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: legacy token specials once, adapter pack key params,
ingest split bounds`.

## Changes (explicit paths)

- `streamft/data.py`: `_tok()` legacy fallback (tokenizer `__call__` rejecting
  `add_special_tokens`) now obtains empty-text special tokens via
  `tokenizer("")`, strips boundary special tokens from each chunk call and
  adds special tokens once for the whole text; kwarg path unchanged.
- `streamft/adapter.py`: `main()` packer includes extra key params correctly
  when building adapter metadata/params (no lost extra-key hyperparameters),
  preserving valid pack layouts.
- `streamft/spiking_ingest.py`: `split_train_valid()` enforces valid minimum
  split sizes/bounds for both halves, raising clean errors instead of
  producing empty/degenerate splits; valid splits unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit24_legacy_special_token_duplication.py` (13),
  `tests/test_streamft_audit24_adapter_pack_extra_key_params.py` (12),
  `tests/test_streamft_audit24_ingest_split_train_valid.py` (19) - 44 tests
  copied from temp `streamft_audit24`.

## Verification

- Combined temp integration mirror (`integrate_streamft24`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **44 passed**; all `tests/test_streamft*.py`
  **915 passed, 14 warnings** (871 prior + 44 new) in 95.6 s.
- Audit evidence: base->fixed hidden counts 7f/6p->13p (legacy special tokens),
  7f/5p->12p (adapter pack params), 14f/5p->19p (ingest split bounds);
  existing copied suite 908 passed on base/fixed_all in audit; probes captured
  before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
