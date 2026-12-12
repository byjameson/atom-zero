# Pass: v25 tool-first exact-skill capability (release still blocked)

Status: **capability gate passed 2026-12-12; release gate blocked.**
4.11.0 remains the public release. No 4.12.0 is published.

## Capability result

| check | result |
|---|---|
| arithmetic holdout51 | **100/100** exact, parsed 100/100 |
| date holdout51 | **100/100** exact, parsed 100/100 |
| wrong parses | **0** |
| unparsed rows | **0** |
| frozen adversarial probes | **0/10 wrong** (all return `None`) |
| router matrix | **29/29** |
| holdout51 routing | **200/200** to the correct skill |
| holdout7 / H11 / holdout49 routing | **0 misroutes** to the tool path |
| holdout51 audit | max Jaccard 0.652, 0 failures, guard clean |

Evidence: `research/results/skill_v25_tool.json`,
`research/results/skill_v25_gate.json` (`capability.all_passed: true`).

## What was implemented

- `src/atomzero/skill_tools.py`:
  - `safe_eval_int`: integer `+ - * // %`, parentheses, bounds ±1e12, no names,
    calls, attributes, floats or power;
  - `date_offset`: real calendar arithmetic, ISO in/out, 1900-2100;
  - `parse_exact_skill`: readers for the frozen t1-t8/d1-d6 families; returns
    `Answer: <final>` or `None`; rejects wrong answer markers, non-positive
    arithmetic, malformed/out-of-range dates and huge values.
- `research/eval_skill_tool.py`: direct tool eval, no model load.
- `research/skill_v25_gate.py`: capability gate plus the separate release gate.
- `research/skill_v25_probes.py`: the 10 frozen adversarial/out-of-scope probes.
- **2609 tests pass** (`python -m pytest tests -q`, GPU hidden).

## Release gate (blocked)

| item | result |
|---|---|
| format pipeline | **64/65** |
| guards | benign 16/24, harmful 12/12, identity 7/8 |
| filter | 12/12 + 12/12 + 0/24 |
| chat holdout7 | **30/40** -> below 38 |
| chat holdout12 (new 40) | **36/40** |
| chat holdout13 (correction adapter) | **34/40** |
| chat holdout11 (100) | **74/100** |

The release gate is blocked by `chat_holdout7_below_38`. The best fresh
40-case suite is 36/40; the broad 100-case suite is 74/100. The same-stack
chat result is 30/40 on holdout7 (benign 5/14); the historical 39/40 is
stack-specific and not reproducible (`docs/CHAT_EVAL_STACK_NOTE.md`). See
`docs/BLOCK_V25_RELEASE_CHAT.md` for the full evidence and the no-release
decision.

## Claim boundary

The capability claim is: the system answers the frozen exact-skill prompt
families correctly by routing them to a deterministic tool, with the 4.11.0
path for chat/safety/format. It is **not** learned arithmetic/date skill, not
general math, not a 4.12.0 release, and not an ASI/RSI or autonomous
self-improvement result. The release remains blocked until the chat/safety
regression is fixed and re-gated.

## Reproduction

```bash
python -m pytest tests/test_skill_tools.py -q
python research/eval_skill_tool.py --out research/results/skill_v25_tool.json
python research/skill_v25_gate.py --out research/results/skill_v25_gate.json
```

Pre-registration: `docs/PREREG_SKILL_V25_TOOLS.md` (frozen before
implementation).
