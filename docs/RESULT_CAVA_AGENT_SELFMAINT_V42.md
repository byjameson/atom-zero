# RESULT: Cava Agent harness gate v42 - 1/1

Status 2026-12-15: the pre-registered v42 **harness self-maintenance** gate
observed **1/1**. The 14B agent made `extract_region_block` strip
`find:`-prefixed selector echoes, so the v41 corruption cannot repeat. This
gate is tracked separately from the real-issue tally (16/32). No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `e99c02e3`; one detached worktree under `tmp/cava_gate_v42/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  one `--replace-region` target
  (`research/cava_function_agent.py:extract_region_block:find:body = textwrap.dedent(`),
  strict region semantics, bounded extra repair round, checkpoints, 600 s
  budget and the contract.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  **Pinggy** tunnel (Cloudflare quick tunnels still returned 429); preflight
  returned `OK`.
- Reference proof: hidden tests **3 failed** on the base; **3 passed** after
  `reference_patch.py`; region-selector smoke test passed **3/3**; guard/region
  suites **26 passed**.
- Wall time: **77.4 s**; model calls: 2 (plan + 1 edit); no repair.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V42-T1 strip selector echoes in region blocks | pass | 2 | 67.3 s | none |

The model kept the original assignment and appended filter lines plus a second
empty check:

```python
body = textwrap.dedent(_fenced_body(raw).replace("\ufeff", "")).strip()
lines = [line for line in body.splitlines()
         if not line.strip().startswith("find:")]
body = "\n".join(lines).strip()
if not body:
    raise ValueError("empty region block")
if not body:
    raise ValueError("empty region block")
```

Behaviorally correct (hidden tests passed first try), but the duplicate check is
noise. The human-reviewed fix moves the filter before `dedent` and keeps a
single empty check.

## Additional harness maintenance (same day, human-reviewed)

`_region_statement` now re-anchors stale `find:` selectors on annotated
assignments too: the fallback inspects `ast.AnnAssign` target **and annotation
names**, which covers the v41 corruption shape (`find:matches = ...`). Test:
`test_region_source_reanchors_annotated_assignment_target` (red on base,
green now).

## Verification

- `tests/test_region_edit.py`, `tests/test_guards.py`,
  `tests/test_repair_loop.py`, `tests/test_gate_loop.py`: **34 passed**.
- Harness gates: v36 1/1, v42 1/1.
- Real-issue tally unchanged: 16/32.

## Decision

- Record harness gate 1/1.
- Do not reuse this task after changing the agent/model.
- Next: run the next unused real issue through `research/gate_loop.py`
  (`--validate` then `--run`) to reduce manual steps, and keep the real-issue
  tally separate from harness gates.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v42/results/summary.json`
- `data/cava_selfmaint_v42/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v42/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v42/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v42/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v42/run_gate.py`
