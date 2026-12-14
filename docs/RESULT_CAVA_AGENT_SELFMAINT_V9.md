# RESULT: Cava Agent self-maintenance gate v9 - 1/2

Status 2026-12-15: the pre-registered v9 real-issue gate observed **1/2**, the
**partial** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V9.md`). The hidden tests
failed 2/4 on the base and passed 4/4 with the reference fix; the existing
memory tests passed 23/23 with the reference. The agent fixed the cluster-order
query but broke the long `search` method replacement. No capability, benchmark
or ASI/RSI claim follows.

## Protocol

- Base commit: `0ffec87f`; two detached worktrees under `tmp/cava_gate_v9/`.
- Agent: `research/cava_function_agent.py` with method-focused prompts and the
  new `--require-new` diff-completeness guard (`rowid DESC` must be new).
- Model: Qwen2.5-Coder-7B-Instruct, 4-bit NF4, Kaggle T4 x2, temperature 0,
  fresh pinggy tunnel.
- Preflight: `/health` and a short `/generate` returned `OK`.
- Reference proof: hidden tests **2 failed, 2 passed** on the base;
  **4 passed** after `reference_patch.py`; `tests/test_conversation_memory.py`
  **23 passed**.
- Wall time: **259.8 s** (4.3 min). Total model calls: 8. One run only.

## Results

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V9-T1 search fallback order | fail | 4 | 176.4 s | replaced method lost final `return` and fallback branch |
| V9-T2 cluster order | **pass** | 4 | 62.8 s | added `rowid DESC`; 2/2 tests |

Aggregate: **1/2** (partial).

## Failure analysis

- **T1:** the model returned a replacement `search` body that stopped after
  the hybrid/neural rerank branch. It omitted the final
  `return [dict(r) for r in rows]` and the lexical fallback branch entirely.
  It added `rowid DESC` to the hybrid candidate query instead of the fallback,
  so the diff guard was satisfied while the hidden tests raised
  `TypeError: 'NoneType' object is not iterable`. Both repairs returned the
  same body and were rejected as `edit produced no change`.
- **T2:** the model replaced the short `clusters` method, added
  `rowid DESC`, and passed both regression tests on the first edit.
- The diff-completeness guard worked as specified (a new `rowid DESC` was
  required), but it checks a named substring, not method completeness or the
  correct branch. A truncated replacement can satisfy it.

## Interpretation

Together with v8, the real-issue results are now **2/4 across two gates**
(v8 T2 and v9 T2 passed; v8 T1 and v9 T1 failed). The pattern is consistent:

- short, localized methods are repaired correctly;
- long multi-branch method replacements are truncated or only partially
  edited, and the current repair loop does not recover because it resubmits
  the same body;
- substring-based contract checks are necessary but not sufficient.

The v7 6/6 additive result does not transfer to real repairs. No adjusted
score is claimed.

## Decision

- Record 1/2 as the v9 result; no capability claim.
- Do not reuse these two tasks for a later claim after changing the agent.
- Next (v10, new prereg): add an AST/shape completeness guard (the replacement
  must keep the method's public return paths / parse and return on every
  branch), or replace long methods through smaller targeted function edits.
  Keep the fresh-tunnel preflight and `--require-new`.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v9/results/summary.json`
- `data/cava_selfmaint_v9/results/<task>/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden tests: `data/cava_selfmaint_v9/hidden/`
- Reference: `data/cava_selfmaint_v9/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v9/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v9/run_gate.py`
