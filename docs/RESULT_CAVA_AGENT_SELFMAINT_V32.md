# RESULT: Cava Agent self-maintenance gate v32 - 1/1

Status 2026-12-15: the pre-registered v32 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V32.md`). The
hidden tests failed 1/4 on the base and passed 4/4 with the reference fix;
product expert tests passed 14/14. The first model edit kept `key in allowed`
and deep-copied dict values with a JSON round-trip, so the full allowed field
set survived. No capability, benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `a3fcf3ad`; one detached worktree under `tmp/cava_gate_v32/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `find:` region selector with post-edit assignment-name fallback,
  language-tagged nested-fence parser, incremental checkpoints, 600 s task
  budget, preserve/guard checks and the full-field-set contract.
- Preserve pre-check before freeze: `allowed`, `missing`, `values` in the old
  `from_dict` method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; find-region fallback smoke test
  passed **4/4**; `tests/test_experts.py` **14 passed**.
- Wall time: **87.9 s**; model calls: 2; one edit, no repair round; final trace
  written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V32-T1 ExpertManifest payload aliasing | pass | 2 | 76.6 s | none |

The applied edit was:

```python
values = {key: json.loads(json.dumps(value)) if isinstance(value, dict)
          else value
          for key, value in payload.items() if key in allowed}
```

It preserved every allowed field (the v31 failure mode) and deep-copied the
nested `evals`/`hardware` dicts. The hidden suite's full-field, nested-list
purity, round-trip and missing-field assertions all passed on the first edit.

## Interpretation

- The v31 lesson transferred: after the contract explicitly said "never narrow
  the accepted field set", the model kept `key in allowed`.
- The post-edit assignment-name fallback in `find:` selectors was not needed
  this run (single edit, no repair), but the fallback smoke test confirms it
  re-anchors on the edited statement.
- The model copied only dict values; the stronger product fix deep-copies all
  accepted values, matching the v31 product fix.

## Human-reviewed product fix

The reference behavior was applied to `src/atomzero/experts.py`
(`json.loads(json.dumps(value))` for every accepted key) with the regression
test `test_expert_manifest_from_dict_copies_nested_fields` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **40/40**.

## Decision

- Record 1/1 as the v32 result; real-issue tally is now **11/27**.
- Do not reuse this task after changing the agent/model.
- Next (v33, new prereg): a different module and shape, e.g. a list-typed
  nested field or a two-region repair, with the same full-field contract.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v32/results/summary.json`
- `data/cava_selfmaint_v32/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v32/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v32/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v32/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v32/run_gate.py`
