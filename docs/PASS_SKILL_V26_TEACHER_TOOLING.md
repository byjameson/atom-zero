# Pass: v26 teacher-assisted tool synthesis (not self-generated)

**Superseded by the tool-adapter stage:** Atom Zero's tool adapter later
proposed the accepted tool on its first attempt and holdout17 passed 100/100
(`docs/PASS_SKILL_V26_TOOL_ADAPTER.md`). The teacher-assisted result below
remains as history.

Status: **teacher-assisted gate passed 2026-12-13.** Atom Zero did not write the
accepted tool itself; a local Qwen2.5-3B-Instruct teacher proposed it, and the
Atom Zero sandbox/hidden tests/registry/gate accepted it. This is not a
self-tooling or ASI/RSI claim. 4.12.0 remains the public release.

## Results

- Failure cluster: discovery **3/20** (15%), holdout16 baseline not used for
  tool acceptance.
- Atom Zero self-generated proposals: **4 attempts, all rejected**
  (`docs/REJECT_SKILL_V26_SELF_TOOLING.md`).
- Teacher-assisted proposals: **3 attempts**; the third passed public 6/6,
  validation 6/6 and hidden **28/28**.
- Holdout16 reuse: **100/100**.
- Registry accepted: `data/tool_registry/time_add_minutes.json`
  (code SHA `b9c3655e...`, stage `teacher-assisted`, teacher model recorded).
- Rejected history kept: `data/tool_registry/time_add_minutes_rejected.json`
  (Atom Zero self-generated attempt, status `rejected`).
- v25 exact-skill tools: still 100/100 arithmetic and 100/100 date; no
  regression.
- Gate: `research/results/skill_v26_gate_teacher.json` (`all_passed: true`).

## What is proven

- The loop infrastructure works end to end: failure detection, teacher
  proposal, sandbox, public/validation feedback, hidden tests, persistent
  registry with provenance, fresh-holdout reuse, rejection history and a gate.
- A teacher-assisted tool can be validated and reused without the developer
  hand-writing the domain logic.

## What is not proven

- Atom Zero 1.5B cannot yet propose the tool reliably; its 4 attempts were
  rejected. The accepted tool is **teacher-assisted**.
- No self-generated skill acquisition, no general tool synthesis, no ASI/RSI.
- Holdout16 is a frozen 100-prompt time-arithmetic set; this is one narrow
  domain.

## Next branch

Train or attach a code/tool adapter that moves the teacher's proposal ability
into Atom Zero, then repeat the same loop on a **new** holdout17. Only after
Atom Zero itself produces the accepted tool should the self-tooling claim be
made.

## Evidence

- `research/results/skill_v26_teacher_loop.json`
- `research/results/skill_v26_gate_teacher.json`
- `data/tool_registry/time_add_minutes.json`
- `data/tool_registry/time_add_minutes_rejected.json`
- `data/skills_v26/holdout16.jsonl`
- `research/tool_loop_v26_teacher.py`, `research/tool_sandbox.py`,
  `research/skill_v26_gate.py`
