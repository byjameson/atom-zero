# Cava function agent follow-up - focus prompts and fallback

Status 2026-12-14, after the v3 gate 3/6. This is a development change, not a
new gate result.

## Changes

1. `focus_code(text, name, class_name)` now gives the model only the imports
   plus the target function or class. For `sandbox.run_command` the prompt
   shrank from 6606 to 2308 characters, and it no longer includes unrelated
   functions such as `run_tests`.
2. `extract_function` accepts unfenced or prose-wrapped answers: it finds
   `def <name>` in the raw text and trims trailing prose until the block
   parses.
3. Method targets use the class-focused source, which makes the
   `CavaAgent.pending_constraints` wrapper visible as a class method.

## Offline checks

`data/cava_selfmaint_v3/dev/offline_checks.py` passed:

```text
offline function-agent checks passed
focused chars 2308 full file chars 6606
```

It checks the focus excerpt, unfenced extraction with trailing prose, and
method insertion/indentation.

## Development runs (v3 tasks, already used; not a gate)

| task | result | note |
|---|---|---|
| V3-T3 pending constraints | **pass** | 3/3 tests with class-focused method prompts |
| V3-T4 command duration | fail | model produced a block, but the timeout branch returned `None` and `duration_ms` was missing |

Evidence: `data/cava_selfmaint_v3/dev/t3_focus_fallback.json` and
`t4_focus_fallback.json`. The v3 gate remains **3/6**; no new claim.

## Endpoint status

- A fresh Colab T4 runtime had to reload the 7B model; the download stalled at
  50% once, then completed on retry.
- Cloudflare quick tunnels were rate-limited; pinggy SSH tunnels work but
  expire after 60 minutes and have dropped repeatedly.
- A 14B switch stalled downloading six files at 0% under the 12.7 GB RAM
  limit and was reverted.

A fresh v4 gate needs a stable endpoint. The free Colab path is operational but
too fragile for repeated six-task runs; AWS/Vast resources would need
credentials or balance.

## Storage

- v4: remote `tokens.bin` **3,000,047,934 bytes**, local directory removed and
  verified.
- v5: remote **1.334 / 3.000 GB**, local still present, upload running.

## Import placement and safety fix (after v3)

A follow-up rerun exposed two harness bugs, not model failures:

1. The model returned `from __future__ import annotations` with a function;
   `apply_imports` prepended it above the module docstring, producing
   `SyntaxError: from __future__ imports must occur at the beginning`.
2. The model returned `from atomzero.extractors import extract_claims`, a
   module that does not exist, and the harness applied it blindly.

`apply_imports` now inserts after the docstring and the existing `__future__`
block, skips imports of modules that cannot be resolved, and skips names that
the file already defines. T6 then passed:

- `data/cava_selfmaint_v3/dev/t6_import_fix.json` (3/3 tests).

## Follow-up rerun status

- `results_followup_pre_importfix`: **3/6** (T1, T2, T3 pass; T4, T5, T6 fail;
  T6 failed because of the import placement bug).
- `results_followup_endpoint_abort`: **2/6**, but T3 waited 907 s for an SSL
  handshake, and T4-T6 each made one call before connection resets. This is an
  endpoint abort, not a capability result.
- The Colab pinggy endpoint expired during that rerun; no clean 4/6 full rerun
  exists. The single-task checks show T3 and T6 pass after the fixes; T4 and T5
  still fail.

The original v3 gate remains **3/6** and is preserved as `results_original`.
