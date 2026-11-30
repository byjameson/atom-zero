# Release automation safety

The first version of `research/publish_release.py` was audited before any 3.5
upload. The audit found that a hand-written or stale plan could bypass the
candidate gate, and that token/PyPI/git failure paths could leak credentials
or leave a partial public release. The pipeline was hardened before use.

## What changed

| risk | fix |
|---|---|
| `drift: 0.0` was treated as missing and became `1.0` | explicit `None`/non-finite parsing; zero is preserved |
| `NaN`/`Infinity` passed every comparison | `math.isfinite` checks in `release_pipeline` and `candidate_registry` |
| weak parent metrics could lower the bar | absolute 3.5 floors: `both >= 0.94`, `drift <= 0.19` |
| wrong version/parent could be released | provenance check on candidate `version` and `parent` |
| stale gate JSON could supply an old pass | `gate_candidate` deletes old outputs and fails on non-zero subprocess exit |
| stale release plan could be published | plan is deleted at the start of a new attempt; publisher requires `release_ok is True`, non-dry-run, staged, built, matching version/stage, and re-runs `check_candidate` |
| PyPI token in argv | `TWINE_USERNAME`/`TWINE_PASSWORD` environment only, `--skip-existing`, `twine check` |
| GitHub token in `git remote set-url` | askpass helper reads `GH_TOKEN` from the environment; token is never in argv or `.git/config` |
| forced tag move | refuse if `v<version>` already points at another commit; no force push |
| unrelated staged files committed | explicit allowlist and `git commit -- <paths>` |
| GitHub retry created a duplicate/failed release | get-or-create, PATCH body, upload only missing assets |
| bump rewrote historical release prose | only `pyproject.toml`, `src/atomzero/__init__.py`, `README.md`; version cards and handoff docs are edited separately |
| `--publish` without `--execute-release` did nothing | argument validation now fails |
| `--skip-product` could write `release_ok: true` | it is marked `screening_only` and `release_ok: false` |

## Evidence

```text
python -m pytest tests/test_release_pipeline.py tests/test_candidate_registry.py tests/test_routed_model.py -q
22 passed
```

The tests cover the happy path, equal metrics, product-null, below-parent
both, above-parent drift, self-harm, zero drift, NaN metrics, absolute-floor
bypass, and provenance mismatch.

## Still manual

- Model card, release notes, article and social posts are authored, not
  generated from metrics.
- The publisher is the mechanical step. A human/agent must review the plan,
  the card and the posts before `--execute`.
- The 300M tier has its own gate; the 150M release pipeline is not reused for
  an ungated 300M checkpoint.
