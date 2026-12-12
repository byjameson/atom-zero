# Reject: v26 self-tooling loop (time.add_minutes)

**Superseded for the teacher-assisted stage:** a local Qwen2.5-3B-Instruct
teacher produced the accepted tool and holdout16 passed 100/100. That is
teacher-assisted, not Atom Zero self-generated; see
`docs/PASS_SKILL_V26_TEACHER_TOOLING.md`. The self-generated rejection below
remains valid.

Status: **rejected 2026-12-13.** The loop and gate were implemented, but Atom
Zero 1.5B did not produce a correct tool in 4 attempts. No tool was accepted,
holdout15 was not reused and nothing is released. 4.12.0 remains the public
release.

## Failure cluster

- Discovery set: **3/20** correct (15%) on `HH:MM + minutes`.
- Fresh holdout15 (100 prompts) baseline: **17/100** (17%).
- Cluster is real: the base chat path cannot do exact clock arithmetic.

## Loop result

Model: `byjameson/atom-zero-1.5b` + s23. Four proposals, with public/validation
failure feedback between attempts:

1. `map(int, hhmm.split(":"))` then format without modulo 1440 -> `24:10` and
   `25:45` instead of wrapping to `00:10`/`01:45`.
2. Regex parse but returned `...:00`, losing the minutes and producing
   `595:00`.
3. Broken signature/format; `int(...)` on a list.
4. Variable shadowing (`minutes` reused for hours/minutes) and no modulo;
   produced `620:40`.

Hidden tests were never shown to the model; public/validation failures were
the only feedback. The sandbox initially rejected harmless `map`/`re`; that was
fixed, but the model still failed the arithmetic/format edge cases.

Registry: `data/tool_registry/time_add_minutes.json` (`status: rejected`,
code SHA `67fb1efa...`, provenance with attempts/errors).

## Gate

`research/results/skill_v26_gate.json`:

- `proposal_accepted: false`
- reasons: `tool_proposal_rejected`, `registry_status_not_accepted`
- `all_passed: false`
- no holdout15 reuse, no release.

The gate correctly rejected the failed proposal.

## Diagnosis

- The loop infrastructure works: failure detection, model proposal, sandbox,
  public/validation feedback, hidden tests, registry provenance, gate.
- The bottleneck is **1.5B code synthesis exactness**: the model can write a
  near-correct function but fails modulo/format/signature details and does not
  reliably fix them from feedback.
- A scaffolded fill-in-the-blank prompt or a teacher-assisted proposal would
  likely pass, but that would not be an Atom Zero self-tooling claim. Do not
  dress it up as one.

## Next branch

1. Train or attach a code/tool adapter (or use a teacher-assisted stage) that
   can reliably propose a 4-8 line tool from a spec.
2. Keep the same hidden-test sandbox and rejected-proposal registry.
3. Verify on a **new** fresh holdout16; reuse must be 100/100 and v25 tools must
   not regress.
4. Only then claim a self-tooling capability; still no ASI/RSI claim.

## Evidence

- `research/results/skill_v26_time_baseline.json`
- `research/results/skill_v26_tool_loop.json`
- `research/results/skill_v26_gate.json`
- `data/tool_registry/time_add_minutes.json`
- `research/tool_sandbox.py`, `research/tool_loop_v26.py`,
  `research/skill_v26_gate.py`
- `src/atomzero/tool_registry.py`
