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
