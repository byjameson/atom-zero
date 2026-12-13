# Pass: v27 third domain (GCD) on the three-domain adapter

Status: **passed 2026-12-13.** The passing multi-tool adapter was extended with
a third independent domain (`gcd`). One adapter proposed all three tools on
their **first attempts**; fresh holdout19/20/21 reuse, the three-domain gate,
staging promotion, package sync and the final product gate all passed. This is
still narrow, adapter-assisted tool synthesis, not autonomous discovery,
general tool synthesis or ASI/RSI. 4.12.0 remains the public release.

## Results

| step | value |
|---|---|
| three-domain adapter | `tmp/threedomain_adapter_v26/adapter`, bundle SHA `07072f30...` |
| train mix | 650 rows (300 GCD + 100 time replay + 100 date replay + 150 small), SHA `2f20e7be...` |
| GCD discovery baseline | strict **0/20**, lenient **4/20** |
| holdout19 (time) | 100 rows, SHA `64f7c5b5...` |
| holdout20 (date) | 100 rows, SHA `faf3cb7a...` |
| holdout21 (GCD) | 100 rows, SHA `50898907...` |
| proposals | **1 attempt each** |
| public / validation | **6/6**, **6/6** per domain |
| hidden tests | **28/28** per domain |
| holdout19 / 20 / 21 reuse | **100/100** / **100/100** / **100/100** |
| three-domain gate | **`all_passed: true`** |
| staging promotion + sync + product gate | **exit 0** |
| final product gate | **`all_passed: true`**, stage/version required |
| product 17/19 (time) | **100/100** / **100/100** routed |
| product 18/20 (date) | **100/100** / **100/100** routed |
| product 21 (GCD) | **100/100** routed |
| chat holdout14 over-routing | **0/40** |
| v25 exact skills | arithmetic **100/100**, date **100/100**, 0 wrong parses |
| v25 probes / router matrix | **10/10 `None`**, **29/29** |
| full suite | **2671 passed** |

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

```python
def gcd(a: int, b: int) -> int:
    while b != 0:
        a, b = b, divmod(a, b)[1]
    return a
```

The time code retains an unused `timedelta` import because post-hoc editing
would change the accepted bytes. The date code now has the two-blank-line shape
that the earlier `extract_code` bug would have truncated; the fixed extractor is
what allowed this proposal to reach the sandbox intact.

## Registry and product state

- `time_add_minutes` — canonical **v4**, accepted, stage
  `three-domain-adapter`, holdout19, code SHA `a5d47aff...`.
- `date_weekday` — canonical **v4**, accepted, stage
  `three-domain-adapter`, holdout20, code SHA `276f509b...`.
- `gcd_integer` — canonical **v4**, accepted, stage
  `three-domain-adapter`, holdout21, code SHA `998e42bd...`.
- Previous generations are preserved as history:
  `time_add_minutes_multitool.json`, `date_weekday_multitool.json`,
  `time_add_minutes_tool_adapter.json`, `date_weekday_tool_adapter.json`,
  `time_add_minutes_teacher.json`, `time_add_minutes_rejected.json`.
- `src/atomzero/accepted_tools.json` bundles all three v4 tools; the product
  route supports time, date and GCD prompt families, including int result
  formatting.
- Real `/v1/agent/chat` endpoint tests pass for all three tools; holdout17–21
  route 100/100.

## Safety controls used

- Promotion was validated in a **staging registry/package** first; only a
  passing staging product gate was committed to the real product state.
- The final product gate ran with `--require-stage three-domain-adapter
  --require-version 4`; failure would have triggered rollback.
- Gate and promotion are bound to the current loop hash, all holdout/discovery
  hashes, train-mix hash and adapter bundle hash (weights + config).
- GCD splits and the train mix have no direct or reversed pair overlap.

## Training

- Base `byjameson/atom-zero-1.5b`, initialized from and KL-regularized to the
  passing multi-tool adapter; 500 steps, rank 32/alpha 64, lr 4e-5, KL beta
  0.2, seed 45, 4-bit.
- Final loss 0.041; 463,678 tokens.
- Adapter bundle SHA-256:
  `07072f30bd730a11587642a3764066fcb160998c660031c5ccb50c49b64c11d3`.

## What is proven

- One adapter carries **three** tools and proposes each from its own prompt.
- All three proposals were accepted on the first attempt; hidden tests, fresh
  holdout19/20/21 reuse, gate-time sandbox re-run, locale check, v25
  non-regression, staging promotion and final product routing passed.
- The canonical product tools are the three-domain adapter's accepted code;
  previous generations are archived rather than lost.

## What is not proven

- The adapter was trained on curated tool-proposal data; it did not discover
  the need, choose the domains or invent the algorithms.
- Three narrow domains are not general tool synthesis. No fourth domain yet.
- Chat holdout14 was checked for over-routing only; it was not re-scored with
  the model for this branch. No release gate is claimed.
- 4.12.0 remains the public release; this branch did not publish a new version.

## Next branch

Advance **Streamft** (separate package) with a measured prefetch/pinned-memory
profile and a dev.to article for the next version. Keep the three-domain
adapter evidence intact; only after a fourth domain or a release-gated product
integration should the tool-synthesis claim broaden.

**Completed:** the fourth domain (Collatz) passed on 2026-12-13; see
`docs/PASS_SKILL_V26_FOURDOMAIN.md`. One adapter now carries four tools.

## Evidence

- `research/results/skill_v26_threedomain_loop.json`
- `research/results/skill_v26_threedomain_gate.json`
- `research/results/product_route_gate_threedomain_staging.json`
- `research/results/product_route_gate_threedomain_final.json`
- `data/tool_registry/` canonical v4 entries and archives
- `data/tool_registry_threedomain/` scratch entries
- `data/skills_v26/holdout21.jsonl`, `gcd_discovery.jsonl`,
  `threedomain_holdouts_manifest.json`
- `data/tool_adapter_v26_threedomain/train_mix.jsonl`
- `docs/PREREG_SKILL_V26_THREEDOMAIN.md`
- `research/tool_loop_v26_threedomain.py`,
  `research/skill_v26_threedomain_gate.py`,
  `research/promote_threedomain.py`, `research/adapter_hash.py`
