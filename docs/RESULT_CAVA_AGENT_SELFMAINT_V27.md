# RESULT: Cava Agent self-maintenance gate v27 - 0/1

Status 2026-12-15: the pre-registered v27 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V27.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; product citation
tests passed 5/5. The model produced the correct deep-copy logic in all three
attempts but wrapped it in a nested empty code fence, so the extractor saw an
empty region and rejected every edit. No capability, benchmark or ASI/RSI
claim follows.

## Protocol

- Base commit: `5ade46b3`; one detached worktree under `tmp/cava_gate_v27/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, task contract,
  `--guard-attr copy`, fixed explicit-target selection and region imports.
- Preserve pre-check before freeze: `accepted=True`, `probabilities=True`,
  `citation_probability=True` in the old method source.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`CitationGate.filter:stmt:8`) passed **4/4**;
  `tests/test_citation_gate.py` **5 passed**.
- Wall time: **159.8 s**; model calls: 4; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V27-T1 citation filter nested aliasing | fail | 4 | 149.8 s | every reply double-fenced; extractor saw empty region |

The first reply contained:

```
``` ```python
for hit, score in zip(hits, scores):
    ...
    item = json.loads(json.dumps(hit))  # Create a deep copy of the hit
    ...
```
```

The next two replies repeated the same nested fence with
`copy.deepcopy(hit)`. `extract_region_block` matched the empty outer block and
raised `ValueError: empty region block` each time; the worktree diff is empty.
The candidate logic itself was directionally correct.

## Harness fix after the gate

`extract_function`/`extract_region_block` now normalize an empty outer fence
(` ``` ```python ... ``` `) before matching, so nested-fence replies are
parsed instead of rejected. Guard/region tests passed **20/20**, including a
new nested-fence regression test.

## Human-reviewed product fix

The reference behavior (`item = json.loads(json.dumps(hit))`) was applied to
`src/atomzero/citation_gate.py`, and
`test_citation_filter_copies_nested_hit_values` was added to
`tests/test_real_issue_regressions.py` covering nested dict and list isolation.
Targeted tests passed **37/37**.

## Decision

- Record 0/1 as the v27 result; real-issue tally is now **9/22**.
- Do not reuse this task after changing the agent/model.
- Next (v28, new prereg): keep the preserve pre-check and guard attrs, use a
  fresh long-method issue, and verify the model's reply shape/extractor path
  explicitly. Nested fences are now covered by tests.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v27/results/summary.json`
- `data/cava_selfmaint_v27/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v27/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v27/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v27/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v27/run_gate.py`
