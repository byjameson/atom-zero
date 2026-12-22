# RESULT: Streamft audit round 19 integration (2026-12-22)

Parent repo: `C:\Users\biris\Desktop\opencode\ai gelistir` (local-only, no
push). Commit - `streamft: validate serve chat requests, evals expect strings,
adapter geometry inputs`.

## Changes (explicit paths)

- `streamft/serve.py`: `Handler.do_POST()` validates `Content-Length`, JSON
  object shape, `messages` list of dicts with string content (falling back to
  string `prompt`), and non-bool integer `max_tokens` clamped to 1..256; client
  input errors return HTTP 400 without calling `model.generate`; unexpected
  exceptions stay HTTP 500.
- `streamft/evals.py`: keyword adherence computation requires `item["expect"]`
  to be a string (rejecting/marking malformed non-string expect values instead
  of iterating characters or leaking errors).
- `streamft/lora.py`: `adapter_geometry()` validates mapping state/meta,
  string keys, tensor `.A/.B` values, ranks/shapes and metadata before deriving
  geometry, raising clean `ValueError` on malformed inputs while valid adapters
  are unchanged.
- New separate hidden test files:
  `tests/test_streamft_audit19_serve_request_validation.py` (13),
  `tests/test_streamft_audit19_evals_expect_string.py` (11),
  `tests/test_streamft_audit19_adapter_geometry_validation.py` (15) - 39 tests
  copied from temp `streamft_audit19`.

## Verification

- Combined temp integration mirror (`integrate_streamft19`, copies of parent
  `streamft/*.py` + `pyproject.toml`, all 3 reference patches applied via
  `--repo`, each anchor count 1): applied cleanly, `py_compile` ok.
- Parent repo new hidden files **39 passed**; all `tests/test_streamft*.py`
  **724 passed, 14 warnings** (685 prior + 39 new) in 78.0 s.
- Audit evidence: base->fixed hidden counts 8f/5p->13p (serve requests),
  6f/5p->11p (evals expect string), 8f/7p->15p (adapter geometry); targeted
  53/64/66 passed on base and fixed mirrors; full existing suite 685 passed on
  base and fixed_all; probes captured before/after.
- `streamft/tmp/` remains untracked/unstaged; no unrelated parent files staged.
  No capability/ASI claim; maintenance correctness work.
