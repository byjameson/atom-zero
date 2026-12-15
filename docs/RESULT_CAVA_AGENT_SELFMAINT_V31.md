# RESULT: Cava Agent self-maintenance gate v31 - 0/1

Status 2026-12-15: the pre-registered v31 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V31.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product job tests
passed 23/23. The first model edit changed the `values` filter to only four
mutable fields, dropping required scalar fields; the repair selector no longer
matched the edited statement. No capability, benchmark or ASI/RSI claim
follows.

## Protocol

- Base commit: `16641634`; one detached worktree under `tmp/cava_gate_v31/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `find:` region selector, language-tagged nested-fence parser, incremental
  checkpoints, 600 s task budget, preserve/guard checks and contract.
- Preserve pre-check before freeze: `allowed`, `missing`, `values` in the old
  `from_dict` method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; find-region smoke test passed
  **4/4**; `tests/test_jobs.py` **23 passed**.
- Wall time: **115.3 s**; model calls: 3; final trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V31-T1 JobSpec payload aliasing | fail | 3 | 105.4 s | filter over-narrowed; required fields dropped; repair selector stale |

The applied first edit was:

```python
values = {key: json.loads(json.dumps(value))
          for key, value in payload.items()
          if key in ("command", "inputs", "outputs", "env")}
```

It deep-copied the mutable values but replaced `key in allowed` with a
four-field filter, dropping `job_id`, `image`, `timeout_s` and `redundancy`.
The hidden test failed on required-field validation. The repair attempt used
`find:values = {key: value...`, but the first edit had already changed that
statement shape, so the selector raised
`ValueError: statement not found for selector`. The worktree diff retains the
bad first edit.

## Interpretation

- The model found the right mechanism (JSON deep copy) but over-narrowed the
  filter and lost scalar fields.
- `find:` selectors are stable on the initial source but can become stale after
  an earlier applied edit. Future runs should re-anchor the selector from the
  current source or use a stable AST path.
- The incremental trace and checkpoint path worked.

## Human-reviewed product fix

The reference behavior was applied to `src/atomzero/jobs.py`
(`json.loads(json.dumps(value))` for accepted keys, `key in allowed` kept) with
the regression test `test_jobspec_from_dict_copies_nested_payload_fields` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **60/60**.

## Decision

- Record 0/1 as the v31 result; real-issue tally is now **10/26**.
- Do not reuse this task after changing the agent/model.
- Next (v32, new prereg): make `find:` selectors re-anchor after edits (or
  reject repair when the original selector no longer exists), and use a fresh
  single-region issue with an exact field-set contract.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v31/results/summary.json`
- `data/cava_selfmaint_v31/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v31/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v31/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v31/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v31/run_gate.py`
