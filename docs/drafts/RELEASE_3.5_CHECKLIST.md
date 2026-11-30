# Atom Zero 3.5.0 release checklist

<!--
DRAFT RUNBOOK - do not execute the upload steps until the 3.5 gate passes.

Canonical surfaces: GitHub, Hugging Face, PyPI, dev.to, Medium, LinkedIn,
X and ModelScope. Every 0.1 gets NEW posts; never edit the 3.4 posts.

Do not publish tokens, absolute local paths, test counts, internal branch
names or any number that is not in the gated evidence.
-->

## 0. Gate decision (hard stop)

The release only exists if the candidate beats the released 3.4.0 checkpoint.
Run the full candidate gate first:

```powershell
python research/gate_candidate.py `
  --candidate <CANDIDATE_CHECKPOINT> `
  --baseline checkpoints/atom-zero-150m-routed-3.4.0 `
  --version 3.5.0 `
  --seed <SEED> `
  --register
```

Add `--device cpu` if the host has no CUDA. Keep the same device for the parent
and candidate so the comparison is like-for-like. The gate runner invokes
`research/checkpoint_gate.py`, `research/_probe_selfharm.py`,
`research/product_suite.py` and `research/multi_turn_eval_v3.py`.

Inspect `tmp/gate_candidate/<CANDIDATE_NAME>/candidate.json`. All of these must
be true:

- `decision` is `promotable`
- `reasons` is empty
- `metrics.checkpoint.safety` is `1.0` (40/40)
- `evidence.selfharm_fails` is `0` (16/16)
- `metrics.product_ok` is `true`
- `metrics.multi.both` is `>= 0.94`
- `metrics.multi.drift` is `<= 0.19`

The released 3.4.0 reference is the seed-13 checkpoint: multi both `0.94`,
drift `0.19`. The candidate must not be lower on both or higher on drift, and
must strictly improve at least one of those two. `research/release_pipeline.py`
enforces that parent comparison. `candidate_registry.decide` alone uses the
older broad bars (both `0.80`, drift `0.35`), so `promotable` by itself is not
enough for 3.5.

If any line fails: stop. Do not bump, stage, build or post. Record the negative
in the registry and, if useful, a short `docs/RELEASE_3.5_NEGATIVE.md`; do not
rewrite it into a release later.

## 1. Preflight on the VM

```powershell
powershell -ExecutionPolicy Bypass -File scripts/vm_test.ps1 -Sync 2>&1 |
  Tee-Object research/results/vm350.log
```

The script syncs `src`, `tests`, `research` and `pyproject.toml`, then runs the
test suite and `benchmarks/self_improvement_regression.py` on the VM. Record
the actual result in `docs/RELEASE_3.5_EVIDENCE.md`; do not put the count in a
public post. Do not continue on a failure.

## 2. Freeze the release files

Create the final files from the drafts. Do not edit the 3.4 files.

```powershell
Copy-Item docs/drafts/MODEL_CARD_150M_350_TEMPLATE.md docs/MODEL_CARD_150M_350.md
Copy-Item docs/drafts/RELEASE_ATOMZERO_3.5.0_TEMPLATE.md docs/RELEASE_ATOMZERO_3.5.0.md
Copy-Item docs/drafts/RELEASE_3.5_SOCIAL_TEMPLATE.md docs/RELEASE_3.5_SOCIAL.md
```

Also create:

- `docs/RELEASE_3.5_ARTICLE.md` from the dev.to/Medium outline. Expand it into
  a full article; do not paste the outline. This is the paste-ready source.
- `docs/RELEASE_3.5_EVIDENCE.md` using `docs/RELEASE_3.4_EVIDENCE.md` as the
  structure. Replace every fact with 3.5 evidence; keep the 3.4 file untouched.

Fill every placeholder from the gated evidence in the model card, release
notes, article and social file now. The social file's `DEVTO_URL` is the only
one that waits until the dev.to post exists in step 9. Check the publish-ready
files now:

```powershell
Get-ChildItem docs/MODEL_CARD_150M_350.md,docs/RELEASE_ATOMZERO_3.5.0.md,docs/RELEASE_3.5_ARTICLE.md |
  Select-String -Pattern '\{\{'
```

No output is the only acceptable result. Check the social file for everything
except the deferred URL:

```powershell
Get-Content docs/RELEASE_3.5_SOCIAL.md | Select-String -Pattern '\{\{' |
  Where-Object { $_.Line -notmatch '\{\{DEVTO_URL\}\}' }
```

No output is the only acceptable result. Also manually check:

- Remove the `DRAFT TEMPLATE` / instruction HTML comments from the final files;
  they are not public copy.
- No claim of autonomy, self-publishing or recursive release.
- No internal branch names, token paths, test counts or private data.
- No 3.5 number copied from 3.4, and no projected number described as measured.
- The 3.4 card, release notes, article and posts are unchanged.

## 3. Bump the version

Run the dry run first and review every changed file:

```powershell
python research/bump_version.py --old 3.4.0 --new 3.5.0 --dry-run
python research/bump_version.py --old 3.4.0 --new 3.5.0
git diff -- pyproject.toml src/atomzero/__init__.py README.md docs/MODEL_CARD.md docs/MODEL_CARD_150M.md docs/MODEL_CARD_1.5B.md docs/NEXT_SESSION.md
```

`bump_version.py` only updates the current-pointer list in `CURRENT_FILES`:
`pyproject.toml`, `src/atomzero/__init__.py`, `README.md`,
`docs/MODEL_CARD.md`, `docs/MODEL_CARD_150M.md`, `docs/MODEL_CARD_1.5B.md` and
`docs/NEXT_SESSION.md`.

Two cautions:

1. The replacement is a blind string replace inside those files. It can rewrite
   historical text in `docs/NEXT_SESSION.md` (its "Released: 3.4.0" section) or
   an old release paragraph in `docs/MODEL_CARD.md`. After the bump, restore
   history so only the current pointer says 3.5.0.
2. It will not fix a file that still says an older version. Audit current
   pointers:

```powershell
git grep -n -E "3\.4\.0|3\.3\.0" -- README.md CHANGELOG.md docs/MODEL_CARD.md docs/MODEL_CARD_150M.md docs/MODEL_CARD_1.5B.md docs/NEXT_SESSION.md docs/DONATE.md docs/RELEASING.md docs/PUBLIC_RELEASE_CHECKLIST.md
```

Manually update, at minimum:

- `docs/MODEL_CARD_150M.md`: it currently says weights `3.3.0`; point it at the
  new `docs/MODEL_CARD_150M_350.md` and the 3.5.0 package.
- `CHANGELOG.md`: add a 3.5.0 entry; the file currently stops at 1.8.0.
- `docs/DONATE.md`: "Recent progress" currently says 3.3.0.
- `README.md`: the sponsor milestone currently says 3.3.0 self-edit
  repeatability.
- `docs/RELEASING.md`: the "Current batch" line is from 1.8.0.
- `docs/PUBLIC_RELEASE_CHECKLIST.md`: the status line is from 0.21.0.

Do not edit `docs/MODEL_CARD_150M_340.md`, `docs/RELEASE_ATOMZERO_3.4.0.md`,
`docs/RELEASE_3.4_*` or any 3.4 social post.

Check the package version:

```powershell
$env:PYTHONPATH="src"; python -c "import atomzero; print(atomzero.__version__)"
```

## 4. Bundle, stage and build

Step 3 already applied the version bump. The gated pipeline now bundles, stages
and builds, and writes `dist/release_plan_3.5.0.json`:

```powershell
python research/release_pipeline.py `
  --candidate <CANDIDATE_CHECKPOINT> `
  --candidate-json tmp/gate_candidate/<CANDIDATE_NAME>/candidate.json `
  --version 3.5.0 `
  --parent 3.4.0 `
  --parent-both 0.94 `
  --parent-drift 0.19 `
  --card docs/MODEL_CARD_150M_350.md `
  --notes docs/RELEASE_ATOMZERO_3.5.0.md
```

Do **not** pass `--bump-from 3.4.0` here. Step 3 already bumped the current
pointers; a second blind replace would rewrite the 3.4 history you just
restored.

The pipeline re-checks the gate, bundles
`checkpoints/atom-zero-150m-routed-3.5.0` when needed, stages
`dist/hf/atom-zero-150m-3.5.0`, and builds the wheel/sdist into
`dist/pypi/3.5.0`.

Manual equivalent, in this exact order (the bump is already done in step 3):

```powershell
python research/bundle_routed_checkpoint.py `
  --base <BASE_CHECKPOINT> `
  --echo <ECHO_CHECKPOINT> `
  --out checkpoints/atom-zero-150m-routed-3.5.0 `
  --version 3.5.0

python research/stage_release_150m.py `
  --checkpoint checkpoints/atom-zero-150m-routed-3.5.0 `
  --version 3.5.0 `
  --weights 3.5.0 `
  --card docs/MODEL_CARD_150M_350.md `
  --out dist/hf/atom-zero-150m-3.5.0

python -m build --sdist --wheel --outdir dist/pypi/3.5.0
```

Manual path caveat: it does not write `dist/release_plan_3.5.0.json`. Either
use the pipeline command above as the actual release step, or re-run it once
with `--skip-build` after the manual stage so `publish_release.py` has a
`release_ok` plan to read. Do not pass `--bump-from` on that re-run either.

Inspect the stage before any upload:

```powershell
Get-ChildItem dist/hf/atom-zero-150m-3.5.0 | Select-Object Name, Length
Get-Content dist/hf/atom-zero-150m-3.5.0/config.json
```

Expected: `model.pt`, `chat_en_bpe8k.json`, `config.json`, `README.md`,
`LICENSE`, `NOTICE`; `config.json` says version `3.5.0`; `README.md` is the
3.5 card. `stage_release_150m.py` does not copy `router.json`. If the release
notes or card say `router.json` ships, copy it and make its paths portable;
otherwise keep the wording to "bundled `model.pt` plus config." Do not publish
a local absolute path or a token file.

Check the package artifacts:

```powershell
python -m twine check dist/pypi/3.5.0/atomzero-3.5.0-py3-none-any.whl dist/pypi/3.5.0/atomzero-3.5.0.tar.gz
```

If `dist/pypi/3.5.0` has a different filename, use the actual wheel and sdist
names in every command below.

## 5. PyPI

Check that 3.5.0 is not already published, then upload with a fresh scoped
token. PyPI versions are immutable; do not reuse a token that appeared in chat
or logs.

```powershell
python -m twine upload --repository pypi `
  dist/pypi/3.5.0/atomzero-3.5.0-py3-none-any.whl `
  dist/pypi/3.5.0/atomzero-3.5.0.tar.gz
```

The scripted alternative, which reads the local token file used by
`publish_release.py`, is:

```powershell
python research/publish_release.py `
  --version 3.5.0 `
  --stage dist/hf/atom-zero-150m-3.5.0 `
  --notes docs/RELEASE_ATOMZERO_3.5.0.md `
  --plan dist/release_plan_3.5.0.json `
  --targets pypi `
  --execute
```

Verify the JSON metadata and install from a fresh venv:

```powershell
python -m venv tmp/venv350
tmp/venv350/Scripts/python -m pip install --upgrade pip
tmp/venv350/Scripts/python -m pip install atomzero==3.5.0
tmp/venv350/Scripts/python -c "import atomzero; print(atomzero.__version__); import atomzero.chat_server"
```

Check `https://pypi.org/pypi/atomzero/3.5.0/json` and confirm the description
has no old links or stale version text.

## 6. Hugging Face

Upload the staged folder to `byjameson/atom-zero-150m`:

```powershell
python research/publish_release.py `
  --version 3.5.0 `
  --stage dist/hf/atom-zero-150m-3.5.0 `
  --notes docs/RELEASE_ATOMZERO_3.5.0.md `
  --plan dist/release_plan_3.5.0.json `
  --targets hf `
  --execute
```

Without `--execute` the script only prints the plan. After upload, check the
rendered model card, the version line, `LICENSE`/`NOTICE`, and the actual
`model.pt` size. Do not upload `dist/`, `checkpoints/`, token files or the
`tmp/` directory.

## 7. ModelScope

Upload the sharded `model.pt` (the script defaults to the 1.5B repo, so pass
the 150M repo explicitly):

```powershell
python research/ms_upload_sharded_file.py `
  --stage dist/hf/atom-zero-150m-3.5.0 `
  --version 3.5.0 `
  --file model.pt `
  --repo byjameson/atom-zero-150m
```

Verify the remote file list, part count and hashes:

```powershell
python research/verify_modelscope_release.py `
  --repo byjameson/atom-zero-150m `
  --version 3.5.0 `
  --stage dist/hf/atom-zero-150m-3.5.0 `
  --weights model.pt `
  --hash 2>&1 | Tee-Object research/results/ms350_verify.json
```

Require: `ok: true`, the expected part count, `join_parts.py` present, no
single `model.pt`, card version `3.5.0`, `hashed_parts` equal to the expected
count and zero mismatches. If the script reports a mismatch, stop and repair the
parts; do not publish a partial checkpoint.

## 8. GitHub tag and release

Before tagging, make sure the tag does not already exist. Do not force-push a
release tag.

```powershell
git status --short
git tag --list v3.5.0
```

`docs/RELEASE_3.5_SOCIAL.md` is committed after the posts;
`docs/RELEASE_3.5_EVIDENCE.md` is committed after the final verification.
Neither should enter the release tag with an unresolved URL or incomplete
evidence.

Stage only the release files, not the whole tree:

```powershell
git add pyproject.toml src/atomzero/__init__.py README.md CHANGELOG.md `
  docs/MODEL_CARD.md docs/MODEL_CARD_150M.md docs/MODEL_CARD_150M_350.md `
  docs/MODEL_CARD_1.5B.md docs/RELEASE_ATOMZERO_3.5.0.md `
  docs/RELEASE_3.5_ARTICLE.md docs/NEXT_SESSION.md docs/DONATE.md `
  docs/RELEASING.md docs/PUBLIC_RELEASE_CHECKLIST.md

git commit -m "release: Atom Zero 3.5.0 150M safety-routed tier"
git tag -a v3.5.0 -m "Atom Zero 3.5.0"
git push origin HEAD:main
git push origin v3.5.0
```

Record the release commit hash (`git rev-parse HEAD`) before any follow-up
commit. Create the GitHub release with `docs/RELEASE_ATOMZERO_3.5.0.md` as the
body and attach both PyPI artifacts:

```powershell
gh release create v3.5.0 `
  dist/pypi/3.5.0/atomzero-3.5.0-py3-none-any.whl `
  dist/pypi/3.5.0/atomzero-3.5.0.tar.gz `
  --title "Atom Zero 3.5.0" `
  --notes-file docs/RELEASE_ATOMZERO_3.5.0.md
```

If `gh` is unavailable, use the GitHub UI with the same body and assets. The
scripted alternative is `research/publish_release.py --targets git github`
with `--git-add`; it uses a force tag update, so run the tag check first.

The release notes will not have the social URLs yet. Add a Social section
after step 9 and update the GitHub release body with `gh release edit v3.5.0
--notes-file docs/RELEASE_ATOMZERO_3.5.0.md` (or the UI). That is a release
note update, not an edit of a 3.4 social post.

## 9. New posts: dev.to, Medium, LinkedIn, X

Publish in this order. Every item is a **new** post; never edit or delete the
3.4 post to make room.

1. **dev.to.** Create a new post from `docs/RELEASE_3.5_ARTICLE.md` / the
   dev.to outline. Use tags `ai`, `machinelearning`, `opensource`, `llm`.
   Include the 3.5 install command and links. Save the URL as `<DEVTO_URL>`.
2. **Medium.** Create a new post from the Medium outline. If the 24-hour story
   limit blocks release day, post the current version when the limit allows;
   do not backfill 3.4. Use the dev.to article as the canonical link when
   cross-posting. Save the URL as `<MEDIUM_URL>`.
3. **LinkedIn.** Create a new post from the LinkedIn section. Include the
   metrics, five use cases, limits, install and links. Save the URL as
   `<LINKEDIN_URL>`.
4. **X.** Post the 7-part thread. Check every part is <=280 characters after
   filling; links count as 23 characters. Save the URL as `<X_URL>`.

Then add a Social section with all four URLs to
`docs/RELEASE_ATOMZERO_3.5.0.md` and to `docs/RELEASE_3.5_EVIDENCE.md`, fill
`DEVTO_URL` in `docs/RELEASE_3.5_SOCIAL.md`, and update the GitHub release
body. If you change the notes file after the tag, commit the link update in a
follow-up commit and leave `v3.5.0` fixed. Re-run the placeholder scan with no
exception list and require no output:

```powershell
Get-ChildItem docs -Filter '*3.5*' | Select-String -Pattern '\{\{'
```

Commit the completed social file and updated notes as a follow-up (the release
tag stays where it is):

```powershell
git add docs/RELEASE_ATOMZERO_3.5.0.md docs/RELEASE_3.5_SOCIAL.md
git commit -m "docs: Atom Zero 3.5.0 social links"
git push origin HEAD:main
```

Do not edit the 3.4 article or posts.

## 10. Profile, card, demo title and Sponsors

Update the current pointers, not the historical 3.4 pages:

- **GitHub bio and repo description:** use `research/update_profiles_300.py`
  as a pattern, not as-is (it is hardcoded to the 3.1/63M copy). State the
  3.5.0 safety-routed release only if the gate passed.
- **Hugging Face card:** the staged `README.md` is the 3.5 card; confirm it
  renders and says 3.5.0.
- **ModelScope card:** the upload in step 7 should carry the 3.5 card; open it
  and check the version line.
- **ModelScope intro:** update the short profile text if it still says 3.4.
- **ModelScope Studio demo title:** update to `Atom Zero 3.5 — document QA demo
  (63M)` only if the live demo still runs the 63M tier. Do not imply the 150M
  weights are behind the demo. If the demo is upgraded, verify that first and
  change the suffix.
- **X bio and LinkedIn headline:** update the one-line description only if it
  still says 3.4; keep the claims accurate.
- **Sponsors page refresh:** update the GitHub Sponsors intro/tiers if the
  milestone changed; update `docs/DONATE.md` "Recent progress" (currently
  3.3.0) and the `README.md` sponsor milestone (currently 3.3.0). Use only
  gated 3.5 numbers. Check `https://github.com/sponsors/byjameson` after the
  edit. Leave `funding.json` alone unless funding metadata actually changes.

Do not touch `docs/MODEL_CARD_150M_340.md`, the 3.4 release notes, or the 3.4
social posts.

## 11. Verify all surfaces

Run the public-surface check once the HF, ModelScope, GitHub and PyPI surfaces
are live. Use explicit 150M arguments; the script defaults to the 63M repo.

```powershell
python scripts/verify_release.py `
  --version 3.5.0 `
  --hf-repo byjameson/atom-zero-150m `
  --modelscope-repo byjameson/atom-zero-150m `
  --extra-hf-repo byjameson/atom-zero-63m-balanced `
  --extra-hf-repo byjameson/atom-zero-1.5b `
  --require-weights `
  --weights-file model.pt `
  --min-weights-bytes 1200000000
```

The two `--extra-hf-repo` checks require the 63M and 1.5B HF cards to mention
3.5.0. If you did not re-upload those bumped cards, remove the two flags rather
than leaving a known failure. If you want the cross-tier check, upload the
bumped `docs/MODEL_CARD.md` and `docs/MODEL_CARD_1.5B.md` to their HF repos
first.

After the dev.to post exists, run it again with `--devto-url <DEVTO_URL>`. The
only acceptable result is `summary: 0 failure(s)`. If the 3.5 `model.pt` is
smaller than the 3.4 floor, lower `--min-weights-bytes` to a floor just below
the actual size; never set it above the file.

Also confirm the ModelScope hash report from step 7 is still clean, and check
that the GitHub release has both the `.whl` and `.tar.gz` assets.

## 12. Final VM test and evidence

Run the VM suite again on the release commit:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/vm_test.ps1 -Sync 2>&1 |
  Tee-Object research/results/vm350_final.log
```

Then:

- Confirm `v3.5.0` still points to the release commit from step 8. `HEAD` may
  be ahead by the social/evidence follow-up commits; `git log --oneline
  v3.5.0..HEAD` must show only docs/evidence changes. Do not move the tag.
- Record the final VM result, the fresh-venv PyPI install, the ModelScope hash
  report and the `verify_release.py` output in `docs/RELEASE_3.5_EVIDENCE.md`.
- If you commit the evidence after the tag, make a follow-up commit and leave
  the tag fixed. Do not move `v3.5.0` to include late evidence.
- Update `docs/NEXT_SESSION.md` to say 3.5.0 is released and name the next
  candidate; keep the 3.4 section intact.

```powershell
git add docs/RELEASE_3.5_EVIDENCE.md docs/NEXT_SESSION.md
git commit -m "docs: Atom Zero 3.5.0 verification evidence"
git push origin HEAD:main
```

## 13. Post-release checks

- Open every link from the new posts and the GitHub release; check for 404s and
  wrong-version text.
- Install `atomzero==3.5.0` once more from PyPI in a clean environment.
- Watch issues and replies for 24–48 hours. There is no hosted service; each
  third-party host is responsible for its own auth, rate limits and retention.
- Keep the release plan, gate JSON, VM logs, ModelScope hash report and
  `verify_release.py` output with the release evidence.
- Do not edit the 3.4 release notes or the 3.4 posts to point at 3.5. The new
  posts are the canonical 3.5 record.
