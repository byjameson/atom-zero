# 3.8.0 release runbook

Status: **waiting for the v4 checkpoint and gate**. Do not publish until every
item below passes. The strict decision is made by
`research/release_3_8_check.py`, not by a single benchmark.

## 0. Inputs

- Candidate: `checkpoints/atom-zero-300m-v4-sft`
- Gate JSON: `tmp/gate_candidate/atom-zero-300m-v4-sft/candidate.json`
- Pipeline report: `tmp/v4_pipeline.json`
- Variant B report: `tmp/v4_variant_b.json`
- Parent reference: 3.7.0 (`dist/3.7.0_candidate.json`)

## 1. Wait for the gate

```powershell
# A pipeline
Get-Content tmp/v4_pipeline.json -Raw
# Variant B only if A is not releasable
Get-Content tmp/v4_variant_b.json -Raw
```

A release is allowed only when the chosen report has
`candidate.release_ok == true` and `status == "done"`.
`gate_hold` means passing bars but no improvement; `gate_reject` means a
regression or a failed safety/product bar. Do not release either.

## 2. Re-run the strict gate

```powershell
python research/release_3_8_check.py --candidate `
  tmp/gate_candidate/atom-zero-300m-v4-sft/candidate.json --json
```

Exit `0` is required. Exit `2` is hold; exit `1` is reject.

Check the metrics that the gate now records from the 200-row product copy
suite (`metrics.product_copy_exact` / `product_copy_key`), not only the
20-row copy triage.

## 3. Stage and version

```powershell
python research/stage_release_300m.py `
  --checkpoint checkpoints/atom-zero-300m-v4-sft `
  --version 3.8.0 --weights 3.8.0 `
  --card docs/MODEL_CARD_300M.md `
  --out dist/hf/atom-zero-300m-3.8.0

python research/bump_version.py --old 3.7.0 --new 3.8.0
python -m build --outdir dist/pypi/3.8.0
```

Update `docs/MODEL_CARD_300M.md`, `docs/RELEASE_ATOMZERO_3.8.0.md`, README and
the release evidence file with the actual gate numbers before building.

## 4. Release plan

```powershell
python research/make_release_plan.py `
  --version 3.8.0 `
  --candidate-json tmp/gate_candidate/atom-zero-300m-v4-sft/candidate.json `
  --parent checkpoints/atom-zero-300m-routed-v9 `
  --parent-both 0.865 --parent-drift 0.305 --parent-final 0.99 `
  --min-both 0.865 --max-drift 0.305 `
  --stage-dir dist/hf/atom-zero-300m-3.8.0 `
  --card docs/MODEL_CARD_300M.md `
  --notes docs/RELEASE_ATOMZERO_3.8.0.md
```

`make_release_plan.py` now calls the strict 3.8 checker and returns exit 3 if
the candidate is not releasable. Do not bypass it.

## 5. Publish (explicit 300M repos)

```powershell
python research/publish_release.py `
  --version 3.8.0 `
  --stage dist/hf/atom-zero-300m-3.8.0 `
  --notes docs/RELEASE_ATOMZERO_3.8.0.md `
  --plan dist/release_plan_3.8.0.json `
  --hf-repo byjameson/atom-zero-300m `
  --ms-repo byjameson/atom-zero-300m `
  --targets hf modelscope pypi github `
  --execute
```

The defaults in `publish_release.py` point at the 150M tier; the explicit
repos above are mandatory.

## 6. Verify

```powershell
python scripts/verify_release.py `
  --version 3.8.0 `
  --hf-repo byjameson/atom-zero-300m `
  --modelscope-repo byjameson/atom-zero-300m `
  --require-manifest --require-weights `
  --min-weights-bytes 500000000
```

`verify_release.py` must report **0 failures**. Also run the VM suite and the
packaged import check in a clean venv.

## 7. New posts and profiles (never edit old posts)

- dev.to new post, X new post/thread, LinkedIn new post, Medium only if the
  editor saves; never republish an old version.
- Update GitHub repo description, profile bio, X bio, LinkedIn headline,
  ModelScope profile introduction, ModelScope Studio title and demo URL,
  GitHub Sponsors bio/introduction/goal.
- Keep 150M as the copy tier; do not claim 3.8.0 replaces it.

## 8. Stop conditions

- Safety/self-harm failure: reject; safety top-up only.
- Copy below 69.0: reject; copy SFT/routing branch.
- Multi below 86.5 or drift above 30.5: reject; replay/routing branch.
- Every bar passes but every axis ties: hold; do not publish.
- Any missing hard-bar metric: block until it is measured.
