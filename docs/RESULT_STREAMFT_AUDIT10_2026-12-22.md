# RESULT: Streamft audit round 10 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: require trusted corroboration, restore failed
rollback state, reject empty verify token`.

## Changes (explicit paths)

- `streamft/spiking_knowledge.py`: `verify()` now selects `d.status, s.trust`
  for other documents and skips rejected rows and unreviewed
  `human`/`untrusted`/`self` rows unless `status == "verified"`; positive
  corroboration additionally requires `o["status"] != "contradicted"`.
  Untrusted/self/rejected/contradicted copies can no longer verify a pending
  reference/community document or create conflicts; trusted pending
  symmetric conflict detection remains.
- `streamft/spiking_ingest.py`: `ingest()` selective-rollback branch now has
  `else: _load(model, state_after)` when the rollback old-task bpb is not
  strictly better, restoring pre-rollback weights so weights, reported `after`
  metrics and saved rejected checkpoints agree; beneficial rollback branch
  unchanged.
- `streamft/verify.py`: `main()` validates `args.token` is a non-whitespace
  string before `_triggers`/adapter loading (`--token must be a non-empty
  string`), preventing empty/whitespace tokens from vacuously matching every
  generated output and producing false provenance passes.
- `tests/test_streamft_audit10_knowledge_corroboration.py` (13 tests),
  `tests/test_streamft_audit10_ingest_rollback.py` (8 tests),
  `tests/test_streamft_audit10_verify_empty_token.py` (9 tests): 30 hidden
  regression tests copied from temp `streamft_audit10` into separate files.

## Verification

- Combined temp integration mirror (`integrate_streamft10`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): all applied cleanly, py_compile ok.
- Parent repo new hidden files **30 passed**; all `tests/test_streamft*.py`
  **406 passed** (376 prior + 30 new, 14 warnings) in 58.4 s.
- Temp audit evidence: individual base->fixed hidden counts 8f/5p -> 13p
  (knowledge), 5f/3p -> 8p (ingest), 5f/4p -> 9p (verify); existing full
  streamft suite 376 passed on base and fixed mirrors; probes captured
  before/after (untrusted copy verified vs pending; rejected rollback weights
  remained vs restored; empty token pass vs SystemExit).
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
