# Pass: v26 tool-adapter-assisted self-tooling

**Second domain:** the same loop later accepted a day-of-week tool from a new
Atom Zero date adapter on its first attempt, with holdout18 100/100 and a
product regression gate (`docs/PASS_SKILL_V26_DATE_TOOL.md`).

**Multi-tool successor:** one adapter now carries both `add_minutes` and
`weekday_of`, with fresh holdout19/20 and a product gate
(`docs/PASS_SKILL_V26_MULTITOOL.md`).

Status: **passed 2026-12-13.** Atom Zero's tool adapter proposed the accepted
`add_minutes` tool on its first attempt; the sandbox, hidden tests, registry
and gate accepted it. This is a narrow, adapter-assisted result, not autonomous
skill discovery or ASI/RSI. 4.12.0 remains the public release.

## Result

| step | value |
|---|---|
| discovery failure cluster | **3/20** (15%) |
| baseline holdout16 | 17/100 (context) |
| adapter | `tmp/tool_adapter_v26/adapter`, SHA `19ab38cd...` |
| proposal attempts | **1** |
| public / validation | 6/6, 6/6 |
| hidden tests | **28/28** |
| holdout17 reuse | **100/100** |
| v25 exact-skill tools | 100/100 arithmetic, 100/100 date (no regression) |
| gate | **`all_passed: true`**, stage `tool-adapter` |
| full suite | **2628 passed** |

Registry history is preserved:

- `time_add_minutes.json` — **accepted**, stage `tool-adapter`
- `time_add_minutes_teacher.json` — accepted, teacher-assisted (history)
- `time_add_minutes_rejected.json` — rejected, raw s23 self-generated (history)

## Training

- 450 rows: 300 time-tool examples (three correct code variants) + 150 small
  functions.
- Base `byjameson/atom-zero-1.5b`, init s23; 600 steps, rank 32/alpha 64,
  lr 4e-5, KL ref s23 beta 0.2.
- Adapter SHA-256: `19ab38cde741ea7239351496f77aeeedf5c1e9a4eefbc878c444df858f7d1bbb`.

## What is proven

- A failure cluster can be detected; Atom Zero's adapter can propose a small
  tool; the sandbox/hidden tests accept it; the tool is persisted with
  provenance; fresh holdout17 reuse is 100/100; v25 tools do not regress.
- The teacher is no longer needed at inference for this domain; the accepted
  proposal came from the Atom Zero tool adapter.

## What is not proven

- The adapter was trained on curated tool-proposal data; the model did not
  discover the need or invent the tool from scratch. This is **adapter-assisted
  self-tooling**, not autonomous self-improvement.
- One narrow domain (HH:MM + minutes) and one tool. No general tool synthesis,
  no ASI/RSI, no general-safety claim.
- 4.12.0 remains the public release; no new release is made from this branch.

## Next branch

Repeat the loop on a second domain with a new adapter/data and a fresh holdout,
or turn the accepted tool into a reusable routed capability with a product
regression gate. Only after multiple domains and fresh reuse should the claim
broaden.

## Evidence

- `research/results/skill_v26_adapter_loop.json`
- `research/results/skill_v26_gate_adapter.json`
- `data/tool_registry/time_add_minutes.json`
- `data/tool_registry/time_add_minutes_teacher.json`
- `data/tool_registry/time_add_minutes_rejected.json`
- `data/skills_v26/holdout17.jsonl`
- `research/tool_loop_v26_adapter.py`, `research/tool_sandbox.py`,
  `research/skill_v26_gate.py`
