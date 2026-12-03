# Releasing Atom Zero

Canonical surfaces: GitHub, Hugging Face, PyPI, dev.to, LinkedIn, X and
ModelScope; Medium is used when the account allows. Reddit is **not used**;
its filters remove posts, so do not post or reply there.

Medium policy: if a release cannot be posted because of the 24-hour story
limit, do **not** backfill it later. Post the current version when the limit
allows; past versions are not reposted.

PyPI metadata is immutable per version. A README-only correction ships with
the next version; it is not retroactively applied to an already-uploaded
release.

Current batch: **4.2.0 is released. Next: the 1.5B coding controller.**
4.2.0 is the gated four-path 300M release: base bpb **1.1717** (-20.5%),
1,000-row final/both/turn/drift **100 / 91.4 / 95.7 / 20.15**, copy 81.0%,
safety 40/40, self-harm 16/16, product_ok. `verify_release.py` reports zero
failures; the VM runs **2014 passed, 1 skipped** and benchmark 20/20. Reddit
is not a surface.

## Release cadence

Releases happen **once every 0.1 minor version**: `3.5.0 -> 3.6.0 -> 3.7.0`
and so on. Every 0.1 boundary is published on all available canonical
surfaces, with new posts rather than edits to old ones; Medium is skipped when
the account is restricted. A candidate that only clears the broad
registry bars but does not beat its parent is recorded and not released.

Intermediate commits stay local. At every 0.1 boundary: bump the version,
update release notes/model cards/docs, run preflight and
`scripts/verify_release.py`, and publish every canonical surface once. Push the
release commit and tag, but do not push each increment.

## 1. Preflight

```powershell
python -m pytest tests -q
python -m build
python -m twine check dist/*
# Optional when AISC is available:
atomzero-audit --aisc-path "<aisc-checkout>" --strict --require-calibration
atomzero-doctor --aisc --aisc-path "<aisc-checkout>"
```

Expected for the next batch: `465 passed` or more.

## 2. PyPI

Use a fresh scoped API token supplied by the owner. Never reuse a token that
has appeared in chat or logs.

```powershell
python -m twine upload dist/atomzero-<version>-py3-none-any.whl dist/atomzero-<version>.tar.gz
```

Check that the JSON description is clean:

```text
https://pypi.org/pypi/atomzero/<version>/json
```

## 3. GitHub

- Commit and push `main`.
- Tag `v<version>`.
- Create a GitHub release.
- Attach the wheel and sdist.

## 4. Hugging Face

Update the model card on
<https://huggingface.co/byjameson/atom-zero-49m>. The card must contain the
current `atomzero` version and must not link to `stream-finetune` docs.

## 5. ModelScope

Update <https://modelscope.cn/models/byjameson/atom-zero-49m>.

- The browser session is logged in for UI checks.
- The README can also be uploaded through the ModelScope Hub API.
- The trainer mirror is <https://modelscope.cn/models/byjameson/streamft>.

## 6. Articles and posts

Publish a **new post** for every 0.1 release; do not silently edit the old one.

- dev.to: create a new post with the current install version and new commands.
- Medium: create a new post from the paste-ready source/HTML.
- LinkedIn: create a new post for every 0.1 release.
- X: post a short release note with the main links.
- Instagram: post a short release note or carousel with the main links.
- Include the author profiles in every post:
  - X: <https://x.com/aigokhan>
  - Instagram: <https://instagram.com/quantsinner>

## 7. Verify all surfaces

```powershell
python scripts/verify_release.py --version <version> --devto-url <url>
```

The script checks PyPI, Hugging Face, ModelScope, GitHub release assets and the
GitHub README, and optionally a dev.to article. It exits non-zero on a mismatch.

## 8. Bridge the trainer

`streamft` is a separate package. Do not add `atomzero` back into its wheel or
description. The trainer repo stays trainer-only.
