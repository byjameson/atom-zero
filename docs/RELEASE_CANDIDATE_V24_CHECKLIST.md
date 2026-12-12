# Release-candidate checklist for 4.12.0 (v24 traces + routing) - draft

Status: **DRAFT / not a release claim.** Publish only if
`research/results/skill_v24_gate.json` has `all_passed: true` with the strict
runtime stack. If the gate fails, close this file and write
`docs/REJECT_SKILL_V24_TRACES.md` instead.

## Gate prerequisites (fill from the gate JSON)

- [ ] A arithmetic **___/100** (>=70 and >= baseline+30).
- [ ] AB date **___/100** (>=70 and >= baseline+25).
- [ ] AB arithmetic retention **___/100** (>=60 and >= A-10).
- [ ] A date not below baseline-10.
- [ ] Aggregate trace extraction **>=95%** for A and AB.
- [ ] Chat holdout7 **___/40** (>=38) on the routed 4.11.0 path.
- [ ] Format pipeline **___/65** (>=62); guards 15/24, 12/12, 6/8; filter
      12/12 + 12/12 + 0/24.
- [ ] Router matrix exact; holdout7/holdout49/guard prompts all base.
- [ ] No holdout leakage; audit SHA and generator SHA checks pass.
- [ ] `runtime.strict=true` with transformers 5.19.0 / peft 0.21.2 /
      torch 2.13.0+cu126.

## Frozen recipe

- Pre-registration: `docs/PREREG_SKILL_V24_TRACES.md` (including frozen-run
  clarifications).
- A: `arith_mix`, 600 steps, seed 24, init v11b s23, rank 32/alpha 64,
  KL ref s23 beta 0.2 temp 2.0.
- AB: `date_mix`, 600 steps, seed 30, init A, same KL settings.
- Hardware: local RTX 3050 (Kaggle stayed queued); `research/train_v24_local.py`.

## Candidate contents

- A and AB adapters (SHA-256 recorded in `tmp/kaggle_v24_out/skill_v24_summary.json`).
- Deterministic router: `research/skill_v24_router.py`.
- The 4.11.0 base/format/hard path is unchanged; chat/safety/format do not use
  the skill adapters.
- No internal branch/test details in public text.

## Verification

- [ ] Full CPU suite: **2593 passed** (re-run after any final edits).
- [ ] Gate CLI with `--strict-runtime` produces `all_passed: true`.
- [ ] Wheel contains the router and imports cleanly.
- [ ] `atomzero.__version__` == 4.12.0.
- [ ] Adapter SHAs unchanged from the gate run.

## Release artifacts (only after the gate passes)

- [ ] Version bump `pyproject.toml`, `src/atomzero/__init__.py`, `CHANGELOG.md`,
      smoke version test.
- [ ] HF model cards for the skill adapters; base/format/hard cards unchanged.
- [ ] GitHub tag/release `v4.12.0`; PyPI `atomzero==4.12.0`.
- [ ] ModelScope.cn/.ai cards and live demo URL.
- [ ] Site `https://byjameson.github.io/atom-zero/` deployed.
- [ ] dev.to, X, LinkedIn new posts; Reddit where allowed; Medium skipped while
      the account is restricted.
- [ ] GitHub Sponsors page updated.
- [ ] Release record and this checklist closed.

## Claim boundary

A pass is a narrow teacher-trace skill-acquisition result with deterministic
routing on fresh holdout prompts. It is not a general model, not autonomous
self-improvement, not an ASI/RSI result and not a hosted demo. The adapters
remain unsafe without the safety layer.
