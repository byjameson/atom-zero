# RESULT: Cava Agent self-maintenance gate v33 - 1/1

Status 2026-12-15: the pre-registered v33 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V33.md`). This is
the first **two-region** task that passes after the v28 timeout blocker: the
model repaired both `ToolRegistry.list` (list-typed nested `triggers` plus
`tests`/`provenance` dicts) and `ToolRegistry.get` (returned internal entry).
The hidden tests failed 2/4 on the base and passed 4/4 with the reference fix;
product tool-registry tests passed 3/3. No capability, benchmark or ASI/RSI
claim follows.

## Protocol

- Base commit: `e7434f80`; one detached worktree under `tmp/cava_gate_v33/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  two `--replace-region` targets, `find:` selectors with post-edit
  assignment-name fallback, incremental checkpoints, 600 s budget,
  preserve/guard checks and the two-region contract.
- Preserve pre-check before freeze: `path` and `self.tools` in `list`,
  `return None` in `get`.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  Cloudflare quick tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; two-region find-selector smoke test
  passed **4/4** (the second selector still matched after the first edit);
  `tests/test_tool_registry.py` **3 passed**.
- Wall time: **116.7 s**; model calls: 5 (plan + 2 edits + 2 repairs); final
  trace written.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V33-T1 ToolRegistry internal-entry leak (two regions) | pass | 5 | 106.9 s | first two edit attempts rejected as `empty region block`; repaired |

The model's final edits were:

```python
# ToolRegistry.get
return json.loads(json.dumps(item, default=str))

# ToolRegistry.list
return [json.loads(json.dumps({key: value for key, value in item.items()
                               if key != "path"})) for item in self.tools]
```

Both regions were required by the hidden suite; neither alone passes it.

## Failure mode detail (harness)

The first edit attempts for **both** regions were rejected with
`ValueError: empty region block`. The raw model output echoed the prompt
instructions as prose and then emitted a **double-opened fence**:

```
 Do NOT return a function or class definition. ...
```python
```python
return [...]
```
```

`extract_region_block` took the first (empty) fenced block because the fence
scan was anchored at the start of the output. The repair round fed the error
back and the model emitted a single fence, so both edits applied and the suite
passed. This cost two extra model calls (5 instead of 3).

## Post-hoc harness hardening (after the gate)

- `extract_region_block` now takes the text between the **last two** fences
  and strips a leading `python`/`py` tag, so leading prose and double-opened
  fences no longer produce an empty region.
- Regression tests added: `test_extract_region_block_ignores_prompt_prose_before_double_fence`
  plus the earlier nested/language-tagged cases; guard/region suites pass.
- This change was made **after** the v33 result was recorded and does not
  change the frozen v33 outcome.

## Human-reviewed product fix

`src/atomzero/tool_registry.py` now returns independent copies:

- `list()` uses `copy.deepcopy` of the path-filtered entry (robust for
  non-JSON values, unlike a JSON round-trip).
- `get()` returns `copy.deepcopy(item)`; `None` fallback unchanged.

Regression test `test_tool_registry_list_and_get_return_independent_copies`
added to `tests/test_real_issue_regressions.py`. Targeted tests:
**54 passed** (tool registry + regressions + guards + region edit).

## Decision

- Record 1/1 as the v33 result; real-issue tally is now **12/28**.
- Do not reuse this task after changing the agent/model.
- Next (v34, new prereg): keep the two-region shape and pick a different
  module, or test the hardened fence parser on a fresh two-region issue.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v33/results/summary.json`
- `data/cava_selfmaint_v33/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v33/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v33/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v33/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v33/run_gate.py`
