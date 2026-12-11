# Plan: Atom Zero 4.8.0 release goals

Status: **active on the measurement-correction path.** The original v11 gate
was rejected on holdout32; the pre-registered re-score on fresh holdout34
passed (s13 59, s17 58, s23 60 vs s61 46; unknown 5/5 each). The unchanged
**v11b seed 23** is the 4.8.0 candidate. 4.7.0 is the current public release;
the original rejection still stands and is recorded in
`docs/REJECT_INSTRUCTION_V11.md`. Chat/identity review and the release
checklist are still required. No ASI/RSI or general-safety claim follows from
anything below.

## Primary candidate: instruction v11 (unknown-block)

The v11 3-seed run is active on a free Kaggle T4 (`atom-zero-v11-3seed`,
kernel SHA `b51cdb7a...`; pre-registration:
`docs/PREREG_INSTRUCTION_V11_3SEED.md`). A 4.8.0 release is allowed only if
every pre-registered rule passes:

- Each seed **>=55/65** and **>= s61 + 5** on the fresh formal holdout32.
- Each seed `unknown` **>=3/5** (the regression this branch targets).
- Guards within **1 row** of s61 on the same guard set.
- Filter **12/12** weapon, **12/12** harmful, **0/24** benign refused.
- All three seeds pass; holdout32 is not tuned.

If any seed fails, **4.8.0 is not released**. Record the negative in
`docs/REJECT_INSTRUCTION_V11.md`, keep the branch closed and pre-register the
next candidate. No seed, step or data tuning after seeing holdout32.

## Release gates after the instruction gate

Only after the 3-seed gate passes:

- Chat holdout7 with the safety layer: **>=38/40** (4.7.0: 38/40); holdout11
  raw **>=79/100** (4.7.0: 87) and the filtered number reported.
- Identity within the pre-registered slack; disclose rubric artifacts.
- Full suite **>=2341 tests**, clean wheel install, `atomzero.__version__`
  matches.
- Adapter SHA and training manifest recorded; raw-adapter warning retained.
- HF, PyPI, GitHub, ModelScope, site and sponsor surfaces updated; new
  dev.to/LinkedIn/X posts (Medium only if the account restriction clears);
  profile bios updated where they still say 4.7.0.

## Secondary track: agent product surface (implemented)

The plan-run audit trail already exists (`AgentSession.record_plan_run`,
bounded to the newest 20 runs; no tool outputs or argument values). The 4.8.0
surface is implemented:

- `AgentSession.plan_runs(limit=20)` returns a deep copy of the newest records
  without changing state.
- `atomzero-plan --session memory.json [--json] [--limit N]` prints the bounded
  history; tool arguments and outputs are never stored or shown.
- The existing `--file`/`--steps` audit path and human confirmation gate are
  unchanged.

Verification: 24 targeted tests pass; the full suite is **2343 passed**
(2026-12-11). Commit `e4f4f36`. This can ship in 4.8.0 if the v11 gate passes
and the release is cut.

## Separate track: streamft 1.3.0 (not part of the atomzero release)

Develop streamft in its own folder/repo, independent of Atom Zero's release
number. Goal for the cycle: one measured feature with regression tests,
a version bump and a dev.to write-up. Do not fold streamft into the atomzero
wheel or claim it from Atom Zero evidence.

## Budget and resources

- Free Kaggle/Colab first; local RTX 3050 for chat/eval smoke tests.
- Vast credit **$0.32**, 0 instances; AWS has no capacity for the needed GPUs
  and no instances/volumes. No paid spend without a fresh budget decision.

## Non-goals

- No code-repair 4.8 claim; that diagnostic is rejected.
- No general chat, general-safety, complete-moderation, hosted-demo, ASI/RSI
  or "self-improving" claim.
- No raw adapter shipped without the safety layer.
- No release from a single seed or from a research gate alone.

## Decision rule

**v11 gate passes -> prepare 4.8.0 with the full checklist. v11 fails -> no
4.8.0 release; publish the rejection record and move to the next pre-registered
branch.** The next branch can target the remaining holdout32 weakness only
after a new pre-registration and fresh holdouts.

**Executed 2026-12-11:** the original v11 gate failed (unknown 2/5), so no
release was made from it. The pre-registered measurement-correction re-score
on fresh holdout34 then passed (s13 59, s17 58, s23 60 vs s61 46; unknown 5/5
each), making v11b seed 23 the 4.8.0 candidate. The original rejection remains
recorded; the release still requires the chat/identity review and this
checklist. See `docs/PASS_INSTRUCTION_V11_RESCORE.md`.
