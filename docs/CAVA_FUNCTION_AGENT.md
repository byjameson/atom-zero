# Cava function agent - constrained plan + per-function rewrite

Status 2026-12-14. This replaces the free-form JSON tool loop that scored 1/6
on the self-maintenance gate.

## Design

`research/cava_function_agent.py`:

1. runs the task tests once and localizes the failing functions from the
   pytest `FAILED` lines and traceback line numbers (Harbor v58 logic);
2. makes one short plan call;
3. applies a deterministic target list supplied by the task metadata:
   - `--replace path:name` - replace one existing function, same signature;
   - `--add path:name` - append one new top-level function;
   - `--add-method path:Class.name` - insert one method into a class;
4. for each target, asks the model for exactly one complete function or method
   in a fenced block, validates it with `ast`, and applies it;
5. runs the tests; if they fail, asks for corrected versions and retries
   (bounded, default 2 rounds). Tests decide success.

The harness handles imports inside the block (deduplicated and prepended),
BOM/UTF-8-sig files, method indentation, duplicate function replacement and
syntax checks before writing.

## Scratch validation

Four scratch repositories, not the gate tasks:

| scratch task | target | result | evidence |
|---|---|---|---|
| duration parsing | replace `parse_duration` | **pass** | `scratch/replace_parse_duration.json` |
| add arithmetic | add `two()` | **pass** | `scratch/add_two.json` |
| stack | add method `Stack.peek` | **pass** | `scratch/add_method_peek.json` |
| calc combo | replace `render`, `scale`; add `describe` | **fail** | `scratch/combo_replace_add.json` |

The first replace run produced a correct `findall` implementation but omitted
`import re`; the repair added the import and the tests passed. The method run
inserted `peek` with correct indentation. The combo run fixed `render` and
`scale` correctly, but `describe(2)` returned `"value=2 -> 4"` instead of
`"2 -> 4"`; the repair repeated the same body and the tests stayed red.

## What changed versus the free-form loop

- No model-chosen tools, no patch duplication, no whole-module rewrites.
- The model only writes one named function or method at a time.
- Deterministic targets mean a test failure cannot silently change the plan.
- The first three scratch tasks pass in 1-2 edit rounds each, versus the
  free-form gate's 1/6.

## Limits

- A 7B model still makes semantic mistakes inside a correct plan (the combo
  `describe` case). The constrained harness narrows the blast radius; it does
  not add reasoning.
- Multi-target tasks can exhaust the repair budget when the model repeats an
  unchanged body.
- The gate still needs a stable endpoint: Cloudflare quick tunnels impose a
  100 s origin timeout and rate-limit new tunnels; SSH tunnels (localhost.run,
  pinggy) work but can drop.

## Next step

Author six fresh gate tasks (new API names, hidden tests, reference patches),
pre-register the protocol and bands, then run once with this pipeline. Do not
reuse the v1 gate tasks; T2-T5 were seen and T6 passed.

## V2 result (2026-12-14)

The pre-registered v2 gate observed **2/6** (T1 and T6 passed), the minimal
band. The run was clean: hidden tests validated 16/16 against reference
patches, then the six tasks ran once. See
`docs/RESULT_CAVA_AGENT_SELFMAINT_V2.md`.
