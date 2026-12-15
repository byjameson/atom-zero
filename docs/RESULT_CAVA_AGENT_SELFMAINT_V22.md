# RESULT: Cava Agent self-maintenance gate v22 - 0/1

Status 2026-12-15: the pre-registered v22 real-issue gate observed **0/1**, the
**blocker** band (`docs/PREREG_CAVA_AGENT_SELFMAINT_V22.md`). The hidden tests
failed 1/4 on the base and passed 4/4 with the reference fix; product adapter
tests passed 32/32. The model's region statement used an unimported `datetime`
and a non-matching `isoformat()` value, and the harness had also auto-localized
two unrelated functions before the explicit region target. No capability,
benchmark or ASI/RSI claim follows.

## Protocol

- Base commit: `46a3a400`; one detached worktree under `tmp/cava_gate_v22/`.
- Agent: `research/cava_function_agent.py` with task graph, `MAX_NEW=2048`,
  `--replace-region`, shape/preserve guards, the task-specific `--contract`
  block, and retry handling.
- Model: **Qwen2.5-Coder-14B-Instruct**, 4-bit NF4, temperature 0, fresh
  pinggy tunnel; preflight returned `OK`.
- Reference proof: hidden tests **1 failed, 3 passed** on the base;
  **4 passed** after `reference_patch.py`; region edit smoke test
  (`promote_candidate:stmt:24`) passed **4/4**; `tests/test_adapter_candidates.py`
  **32 passed**.
- Wall time: **508.8 s**; model calls: 10; one run only.

## Result

| task | result | calls | time | failure mode |
|---|---|---:|---:|---|
| V22-T1 adapter promotion datetime stamp | fail | 10 | 498.0 s | explicit target mixed with 2 auto-localized edits; final statement used unimported `datetime` and `isoformat()` |

Trace details:

- The agent's auto-localization ran because it checked `args.replace` only;
  with no `--replace` target it localized the baseline traceback to
  `conversation_memory._now` and `feedback._now` before adding the explicit
  region edit. Those two unrelated edits consumed model calls and produced
  hallucinated full-function replies rejected by the preserve guard
  (`weights_changed`, `promoted_at`, `candidate_id` missing).
- The valid region reply was:
  `stamp = now.isoformat() if isinstance(now, datetime) else ...`.
  `adapter_candidates.py` does not import `datetime`, so the test hit a
  `NameError`; `.isoformat()` also returns a string without the required `Z`.
- The remaining repair rounds repeated the same three variants; the final
  edit was rejected as `edit produced no change`.

## Harness fixes after the gate

- Explicit targets (`--replace`, `--add`, `--add-method`, `--replace-region`)
  are now collected before auto-localization; auto-localization runs only when
  no explicit target exists.
- Region prompts now include the module's top-level imports so the model can
  see which names (`datetime`, etc.) are actually available.
- Both changes are in `research/cava_function_agent.py` and covered by
  `tests/test_guards.py`; guard/region tests passed **16/16**.

## Human-reviewed product fix

The clean reference behavior (`hasattr(now, "strftime")`, format with
`%Y-%m-%dT%H:%M:%SZ`, string passthrough, `time.gmtime` fallback) was applied
to `src/atomzero/adapter_candidates.py` with the regression test
`test_promote_candidate_datetime_now_is_json_string` in
`tests/test_real_issue_regressions.py`. Targeted tests passed **55/55**.

## Decision

- Record 0/1 as the v22 result; real-issue tally is now **7/17**.
- Do not reuse this task after changing the agent/model.
- Next (v23, new prereg): rerun a fresh unconsumed long-method region-edit
  issue with the fixed explicit-target selection and region imports; keep the
  contract, no-op guard and purity test. Avoid reusing the v22 task.
- No release, Terminal-Bench, capability or ASI claim from this result.

## Artifacts

- `data/cava_selfmaint_v22/results/summary.json`
- `data/cava_selfmaint_v22/results/t1/result.json`, `trace.json`,
  `diff.patch`, `status.txt`
- Hidden test: `data/cava_selfmaint_v22/hidden/test_t1.py`
- Reference: `data/cava_selfmaint_v22/reference_patch.py`
- Reference validation: `data/cava_selfmaint_v22/REFERENCE_VALIDATION.md`
- Runner: `data/cava_selfmaint_v22/run_gate.py`
