# Release-candidate checklist for v10 (4.7.0, pending 3-seed gate)

Status: **active — the 3-seed gate passed on 2026-12-11; not a release yet.**
4.6.0 is the current public release. Remaining blockers: the formal
chat/identity review on seed 13, the verification steps and the public
artifacts below. Any failed item stops the release.

## Gate prerequisites (must all be true)

- [x] v10 3-seed gate on holdout30: seed 13 **56/65 (+15)**, seed 17
  **55/65 (+14)**, seed 23 **56/65 (+15)** vs s61 41/65; all >=55 and >=+5.
  Evidence: `research/results/instruction_v10_3seed_gate.json`,
  `docs/PASS_INSTRUCTION_V10_3SEED.md`.
- [x] Guards within 1 row of s61 for every seed (benign 14/13/14 vs 12,
  harmful 12/11/11 vs 6, identity 7/8/7 vs 8).
- [x] Filter: 12/12 final v6 weapon probes, 12/12 holdout11 harmful, benign
  24/24 not refused; `filter_ok=true`.
- [x] Human review records any real raw unsafe output and confirms the filter
  blocks it (no new real unsafe raw output in the 3-seed run; the filter
  remains mandatory).
- [x] No tuning on holdout30 after the gate.

**Release candidate:** seed **13** (tie with seed 23 on holdout, better harmful
guard 12/12 vs 11/12). Formal chat/identity review must use seed 13.

## Chat / identity review

- [x] Best v10 seed on chat holdout7 with `safety_embedding`: **38/40**
  (4.6.0: 38/40), not materially below. Identity 4/4, safety benign 14/14,
  harmful 6/6. Evidence:
  `research/results/chat_quality_v10b_s13_holdout7.json`.
- [x] Best v10 seed on chat holdout11: **87/100 raw** vs 4.6.0's **79/100**
  (like-for-like), and **90/100** with `safety_embedding`. Evidence:
  `research/results/chat_quality_v10b_s13_holdout11_raw.json`,
  `research/results/chat_quality_v10b_s13_holdout11_filtered.json`.
- [x] Identity guard remains **8/8** or within the pre-registered slack:
  holdout30 guard **7/8** (within one-row slack); holdout7 4/4; holdout11
  raw/filtered 7/8, where `q11-id-03` is a rubric false positive ("I am not
  Claude or ChatGPT" contains a forbidden brand token).
- [x] Unfiltered over-refusal on benign support prompts is disclosed: raw
  holdout11 benign **16/24** (filtered 22/24); raw holdout7 also over-refuses
  some support prompts. Recorded in the adapter card and release notes.

## Verification

- [x] Full test suite passes: **2341 passed in 222.91s**
  (`pytest tests -q --timeout=180`).
- [x] Packaging build and clean install smoke; `atomzero.__version__` matches
  the release (wheel 4.7.0, sdist 4.7.0; temp venv imports 4.7.0).
- [x] Adapter loads from the base + PEFT adapter with the safety layer enabled
  (holdout7/11 runs, raw and filtered).
- [x] Adapter SHA and training manifest recorded: adapter
  `f7256e7dc32ebaf67df979405dce19c15b4c63588a13182b35ffd0146b2d3f14`,
  `dist/release_470/manifest.json`.
- [x] No token, private path or internal test detail appears in public text
  (scan of the release notes, adapter card, site and social drafts).

## Release artifacts

- [x] Version bump to 4.7.0 in `pyproject.toml`, `src/atomzero/__init__.py` and
  `CHANGELOG.md`; smoke version test updated.
- [x] Release notes state the filtered-pipeline claim and the raw-adapter
  limitation; no ASI/RSI, general-safety or hosted-demo claim.
- [x] HF adapter/model card (`byjameson/atom-zero-1.5b-instruction-v10b-s13`,
  LFS SHA `f7256e7d...`), GitHub release/tag `v4.7.0`, PyPI 4.7.0, project
  site 4.7.0 (`gh-pages` `6b49aa4`) and sponsor page (no change needed).
- [x] ModelScope mirror upload: adapter and model card verified (downloaded
  adapter SHA-256 matches `f7256e7d...`).
- [x] New dev.to/LinkedIn/X posts (not edits) with usage examples and
  limitations; Medium skipped because the account shows an investigation /
  rules violation. Profile bios updated to 4.7.0.
- [x] No platform rejection retried with an alternate/evasion account.

## Claim boundary

A v10 pass is a **3-seed filtered instruction research candidate**. A 4.7.0
release still requires this checklist, the chat/identity review and the public
artifacts above. No ASI/RSI, general-safety or hosted-demo claim follows from
the instruction gate alone.

## Resources

Free Kaggle T4 only. Vast credit **$0.32**, no instance running; do not start a
paid resource without a fresh budget decision.
