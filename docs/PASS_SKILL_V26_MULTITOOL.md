# Pass: v26 single multi-tool adapter (time + date)

Status: **passed 2026-12-13.** One adapter was trained on a mixed time+date
tool-proposal set, then proposed both `add_minutes` and `weekday_of` on its
**first attempt** for each domain. Fresh holdout19/20 reuse, the multi-tool
gate, promotion, package sync and the final product gate all passed. This is
still narrow, adapter-assisted tool synthesis, not autonomous discovery,
general tool synthesis or ASI/RSI. 4.12.0 remains the public release.

## Results

| step | value |
|---|---|
| multi-tool adapter | `tmp/multitool_adapter_v26/adapter`, SHA `9d58633a...` |
| train mix | 750 rows (300 time + 300 date + 150 small), SHA `959b0b80...` |
| holdout19 (time) | 100 rows, SHA `64f7c5b5...` |
| holdout20 (date) | 100 rows, SHA `faf3cb7a...` |
| proposals | **1 attempt each** |
| public / validation | **6/6**, **6/6** per domain |
| hidden tests | **28/28** per domain |
| holdout19 / holdout20 reuse | **100/100** / **100/100** |
| multi-tool gate | **`all_passed: true`** |
| promotion | canonical v3, stage `multi-tool-adapter` |
| final product gate | **`all_passed: true`** with required stage/version |
| product holdout17 / 19 (time) | **100/100** / **100/100** routed |
| product holdout18 / 20 (date) | **100/100** / **100/100** routed |
| chat holdout14 over-routing | **0/40** |
| v25 exact skills | arithmetic **100/100**, date **100/100**, 0 wrong parses |
| v25 probes / router matrix | **10/10 `None`**, **29/29** |
| full suite | **2659 passed** |

## Accepted code (exactly as proposed)

```python
from datetime import timedelta

def add_minutes(hhmm: str, minutes: int) -> str:
    hh, mm = map(int, hhmm.split(":"))
    total = (hh * 60 + mm + minutes) % 1440
    return f"{total // 60:02d}:{total % 60:02d}"
```

```python
from datetime import date

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")

def weekday_of(value: str) -> str:
    parsed = date.fromisoformat(value)
    return WEEKDAYS[parsed.weekday()]
```

The time code contains an unused `timedelta` import. It is retained because
post-hoc editing would change the accepted code hash; the gate and tests ran on
the exact proposed bytes.

## Registry and product state

- `data/tool_registry/time_add_minutes.json` — canonical **v3**, accepted,
  stage `multi-tool-adapter`, holdout19, code SHA `a5d47aff...`.
- `data/tool_registry/date_weekday.json` — canonical **v3**, accepted, stage
  `multi-tool-adapter`, holdout20, code SHA `c67d0aae...`.
- Previous accepted tools are preserved as history:
  - `time_add_minutes_tool_adapter.json` (v2, single-domain)
  - `date_weekday_tool_adapter.json` (v1, single-domain)
  - `time_add_minutes_teacher.json`, `time_add_minutes_rejected.json`
- `src/atomzero/accepted_tools.json` is synced from the canonical registry;
  the product route bundles both v3 tools.
- `/v1/agent/chat` endpoint tests pass for both time and date; holdout17–20
  route 100/100 through the actual router.

## Training

- Base `byjameson/atom-zero-1.5b`, init/KL ref s23; 700 steps, rank 32/alpha 64,
  lr 4e-5, KL beta 0.2, seed 36, 4-bit.
- Final loss 0.052; 783,361 tokens.
- Adapter SHA-256:
  `9d58633ab378bc905bfc0ff74b78820eeab844072808827587f97f49926af5d9`.

## What is proven

- One adapter can carry both accepted tools and propose each from its own
  prompt, not two separate single-domain adapters.
- The two proposals were accepted on the first attempt; hidden tests, fresh
  holdout19/20 reuse, gate-time sandbox re-run, locale check, v25 non-regression
  and product routing all passed.
- The canonical product tools are the multi-tool adapter's accepted code, with
  the prior single-domain entries archived rather than lost.

## What is not proven

- The adapter was trained on curated tool-proposal data; it did not discover
  the need, choose the domains or invent the algorithms.
- Two narrow domains are not general tool synthesis. No third domain yet.
- Chat holdout14 was checked for over-routing only; it was not re-scored with
  the model for this branch. No release gate is claimed.
- 4.12.0 remains the public release; this branch did not publish a new version.
- The 150 small-function training slots repeat 25 functions (same recipe as the
  single-domain mixes); time/date examples carry no evaluation answers.
  Holdout19 base times may recur with different deltas, but no exact
  prompt/example pair or label is shared.

## Next branch

Add a third independent domain to the same multi-tool adapter with fresh
holdout21, then require all three tools to be proposed and reused at 100/100
without v25/product regression. Only after that should the claim broaden beyond
two-domain adapter-assisted tool synthesis.

**Completed:** the third domain (GCD) passed on 2026-12-13; see
`docs/PASS_SKILL_V26_THREEDOMAIN.md`. One adapter now carries three tools.

## Evidence

- `research/results/skill_v26_multitool_loop.json`
- `research/results/skill_v26_multitool_gate.json`
- `research/results/product_route_gate_multitool.json`
- `research/results/product_route_gate_multitool_final.json`
- `data/tool_registry_multitool/` (scratch accepted entries)
- `data/tool_registry/time_add_minutes.json`,
  `data/tool_registry/date_weekday.json`
- `data/skills_v26/holdout19.jsonl`, `holdout20.jsonl`,
  `multitool_holdouts_manifest.json`
- `data/tool_adapter_v26_multitool/train_mix.jsonl`
- `docs/PREREG_SKILL_V26_MULTITOOL.md`
- `research/tool_loop_v26_multitool.py`,
  `research/skill_v26_multitool_gate.py`, `research/promote_multitool.py`
