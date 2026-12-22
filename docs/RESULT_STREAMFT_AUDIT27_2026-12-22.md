# RESULT: Streamft audit round 27 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: small-vocab topk eval, short-doc shingle similarity,
corrupt registry validation`.

## Changes (explicit paths)

- `streamft/metrics.py`: `eval_pair()` clamps top-k to `min(5, vocab)` so
  top-k agreement works for tiny vocabularies 1..4 instead of raising
  `RuntimeError: selected index k out of range`; full-vocab behavior unchanged.
- `streamft/spiking_knowledge.py`: `_shingles()` returns one shingle containing
  all tokens for non-empty texts shorter than `k` (empty text -> empty set), so
  identical short claims have similarity 1.0 and independent-domain
  corroboration works; 5+ token Jaccard unchanged.
- `streamft/spiking_ingest.py`: `ingest()` validates `registry.json` right after
  creating `out` (clean `ValueError` naming registry for JSON/OS errors, top
  level dict, `versions` list) before writing any version/rejected checkpoint,
  preventing orphaned versions/duplicate state.
- New separate hidden test files:
  `tests/test_streamft_audit27_eval_pair_small_vocab_topk.py` (12),
  `tests/test_streamft_audit27_knowledge_short_doc_similarity.py` (13),
  `tests/test_streamft_audit27_ingest_corrupt_registry.py` (13) - 38 tests
  copied from temp `streamft_audit27`.

## Verification

- Temp mirror (`integrate_streamft27`, copies of parent `streamft/*.py` +
  `pyproject.toml`, all 3 reference patches applied via `--repo`, each anchor
  count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **38 passed**; all `tests/test_streamft*.py`
  **1037 passed, 14 warnings** (999 prior + 38 new) in 218.9 s.
- Audit evidence: base->fixed hidden counts 7f/5p->12p (eval_pair topk),
  7f/6p->13p (short-doc similarity), 9f/4p->13p (corrupt registry);
  targeted 17/69/67 passed on base/fixed mirrors; probes captured
  before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
