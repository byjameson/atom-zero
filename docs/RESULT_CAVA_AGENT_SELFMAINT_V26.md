# RESULT: Cava Agent self-maintenance gate v26 - 1/1

Status 2026-12-15: the pre-registered v26 real-issue gate observed **1/1**, the
**real fix passes** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V26.md`). The
hidden tests failed 2/4 on the base and passed 4/4 with the reference fix;
product claim tests passed 13/13. The 14B model produced a guarded nested-list
copy on the first edit, with no repair rounds. No capability, benchmark or
ASI/RSI claim follows.

## Protocol

- Base commit: `9043c5fd`; one detached worktree under `tmp/cava_gate_v26/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, task contract, `--guard-attr copy`,
  fixed explicit-target selection and region imports.
- Preserve pre-check before freeze: `claim_id=True`, `support=True`,
  `status=True`, `evidence=True` in the old target function.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`link_evidence:stmt:5`) passed **4/4**; `tests/test_claims.py`
  **13 passed**.
- Wall time: **112.5 s**; model calls: 2 (plan + one edit); one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V26-T1 link_evidence nested-list aliasing | pass | 2 | 101.0 s | none |

The applied edit:

```python
item = {k: v.copy() if isinstance(v, list) else v for k, v in claim.items()} if isinstance(claim, dict) else {"text": text}
```

It passed the hidden isolation tests, the region/shape/preserve checks and
`--guard-attr copy` (the `.copy()` is inside an `isinstance(v, list)` guard).
The worktree diff is a single replaced line (13 diff lines including context).

## Caveat and product fix

The model fix copies top-level list values only; a nested dict inside a claim
mapping would still be shared. The hidden tests targeted the claim list
fields, so the gate is recorded 1/1, but the product uses the cleaner deep-copy
reference (`json.loads(json.dumps(claim))` for dict claims). A regression test
`test_link_evidence_copies_nested_claim_lists` was added to
`tests/test_real_issue_regressions.py`. Targeted tests passed **43/43**.

## Decision

- Record 1/1 as the v26 result; real-issue tally is now **9/21**.
- Do not reuse this task after changing the agent/model.
- Next: continue fresh long-method region-edit issues; keep preserve
  pre-checks, `--guard-attr copy`, contracts and purity tests. Prefer hidden
  tests that cover arbitrary nested mappings when copying is required.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v26/results/summary.json`
- `data/cava_selfmaint_v26/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v26/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v26/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v26/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v26/run_gate.py`
