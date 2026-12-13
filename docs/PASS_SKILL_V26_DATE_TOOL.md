# Pass: v26 second-domain (day-of-week) tool stage

Status: **passed 2026-12-13.** After the first domain (`add_minutes`), Atom
Zero's new date adapter proposed the second tool itself on its **first
attempt**. The sandbox, hidden tests, registry, fresh holdout18 and product
route gate accepted it. This is narrow, adapter-assisted tool synthesis, not
autonomous discovery, general tool synthesis or ASI/RSI. 4.12.0 remains the
public release.

## Results

| step | value |
|---|---|
| discovery baseline (raw s23) | strict **0/20**, lenient weekday-only **2/20** |
| date adapter | `tmp/date_adapter_v26/adapter`, SHA `dfb0e5f1...` |
| proposal attempts | **1** |
| public / validation | **6/6**, **6/6** |
| hidden tests | **28/28** |
| holdout18 reuse | **100/100** |
| registry | `date_weekday` **accepted**, stage `tool-adapter`, code SHA `c67d0aaee4b9...` |
| locale behavior | `tr_TR.UTF-8` probe returns `Sunday`; static check clean |
| product route holdout17 / holdout18 | **100/100** / **100/100** through the router |
| chat holdout14 over-routing | **0/40** |
| v25 exact skills | arithmetic **100/100**, date **100/100**, 0 wrong parses |
| v25 probes / router matrix | **10/10 `None`**, **29/29** |
| date gate | **`all_passed: true`** |
| product gate | **`all_passed: true`** |
| full suite | **2645 passed** |

The accepted code is locale-independent:

```python
from datetime import date

WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday",
            "Saturday", "Sunday")


def weekday_of(value: str) -> str:
    parsed = date.fromisoformat(value)
    return WEEKDAYS[parsed.weekday()]
```

## Product path

- `src/atomzero/accepted_tools.json` now bundles both accepted tools:
  `add_minutes` (holdout17) and `weekday_of` (holdout18).
- `src/atomzero/accepted_tools.py` routes only the frozen prompt families and
  verifies every bundled code hash at load time.
- `src/atomzero/chat_server.py` routes `/v1/agent/chat` and session chat through
  `accepted_tool` before the model/session fallback. A real localhost endpoint
  test covers both the time and date tools.
- Invalid times (`99:99`, `24:00`) and invalid dates (`2026-02-30`) fall back
  instead of answering.

## Training

- 450 rows: 300 weekday-tool examples (three correct code variants) + 150 small
  functions.
- Base `byjameson/atom-zero-1.5b`, init/KL ref s23; 600 steps, rank 32/alpha
  64, lr 4e-5, KL beta 0.2, seed 33.
- Adapter SHA-256:
  `dfb0e5f10cf36de6294baf8c7816747b4c4570e7a15e5fff91d2c16790d1cd65`.

## What is proven

- Two narrow domains now follow the same loop: failure detection → Atom Zero
  adapter proposal → sandbox/public/validation → hidden tests → registry with
  provenance → fresh-holdout reuse → product routing → regression gate.
- The second accepted tool came from Atom Zero's own adapter, not the teacher.
- Accepted tools are deterministic in the product path and do not over-route
  the 40 chat holdout14 prompts.
- v25 exact-skill tools do not regress.

## What is not proven

- The adapter was trained on curated tool-proposal data. The model did not
  discover the need, choose the domain or invent the algorithm on its own.
- Two narrow domains are not general tool synthesis. No ASI/RSI claim.
- Chat holdout14 was checked for over-routing only; it was not re-scored with
  the model for this branch. No release gate is claimed.
- 4.12.0 remains the public release; this branch did not publish a new version.

## Next branch

Add a third independent domain with new data and a fresh holdout21, then test
whether one adapter can propose three tools without degrading the earlier
domains. Only after multi-domain, fresh-reuse and product-regression evidence
should the claim broaden beyond adapter-assisted tool synthesis.

**Completed:** the single multi-tool adapter stage passed on 2026-12-13; see
`docs/PASS_SKILL_V26_MULTITOOL.md`. One adapter proposed both tools and passed
fresh holdout19/20 with the canonical product route.

## Evidence

- `research/results/skill_v26_date_loop.json`
- `research/results/skill_v26_date_gate.json`
- `research/results/product_route_gate.json`
- `research/results/skill_v26_date_baseline.json`
- `data/tool_registry/date_weekday.json`
- `data/tool_registry/time_add_minutes.json`
- `data/skills_v26/holdout18.jsonl` (`c6002e7a...`)
- `data/skills_v26/holdout17.jsonl` (`eb3bdf08...`)
- `data/tool_adapter_v26_dates/train_mix.jsonl` (`007f88b0...`)
- `docs/PREREG_SKILL_V26_DATE_TOOL.md`
- `research/tool_loop_v26_dates.py`, `research/skill_v26_date_gate.py`,
  `research/product_route_gate.py`, `research/sync_accepted_tools.py`
