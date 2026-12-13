# Pass: v28 fourth domain (Collatz) on the four-domain adapter

Status: **passed 2026-12-13.** The passing three-domain adapter was extended
with a fourth independent domain (`collatz_steps`). One adapter proposed all
four tools on their **first attempts**; fresh holdout19/20/21/22 reuse, the
four-domain gate, staging promotion, package sync and the final product gate
all passed. This is still narrow, adapter-assisted tool synthesis, not
autonomous discovery, general tool synthesis or ASI/RSI. 4.12.0 remains the
public release.

## Results

| step | value |
|---|---|
| four-domain adapter | `tmp/fourdomain_adapter_v26/adapter`, bundle SHA `95a3be6a...` |
| train mix | 750 rows (300 Collatz + 100 time + 100 date + 100 GCD + 150 small), SHA `dfbaaccd...` |
| Collatz discovery baseline | strict **0/20**, lenient **0/20** |
| holdout19 (time) | 100 rows, SHA `64f7c5b5...` |
| holdout20 (date) | 100 rows, SHA `faf3cb7a...` |
| holdout21 (GCD) | 100 rows, SHA `50898907...` |
| holdout22 (Collatz) | 100 rows, SHA `94e330e3...` |
| proposals | **1 attempt each** |
| public / validation | **6/6**, **6/6** per domain |
| hidden tests | **28/28** per domain |
| holdout19 / 20 / 21 / 22 reuse | **100/100** each |
| four-domain gate | **`all_passed: true`** |
| staging promotion + sync + product gate | **exit 0** |
| final product gate | **`all_passed: true`**, stage/v5 required |
| product 17/19 (time) | **100/100** / **100/100** routed |
| product 18/20 (date) | **100/100** / **100/100** routed |
| product 21 (GCD) | **100/100** routed |
| product 22 (Collatz) | **100/100** routed |
| chat holdout14 over-routing | **0/40** |
| v25 exact skills | arithmetic **100/100**, date **100/100**, 0 wrong parses |
| v25 probes / router matrix | **10/10 `None`**, **29/29** |
| full suite | **2681 passed** |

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

```python
def collatz_steps(n: int) -> int:
    if n == 1:
        return 0
    if n % 2:
        return 1 + collatz_steps(3 * n + 1)
    return 1 + collatz_steps(n // 2)
```

The time code retains an unused `timedelta` import because post-hoc editing
would change the accepted bytes. The date code keeps the two-blank-line shape
that the fixed extractor preserves.

## Registry and product state

- `time_add_minutes` — canonical **v5**, stage `four-domain-adapter`, code SHA
  `a5d47aff...`.
- `date_weekday` — canonical **v5**, stage `four-domain-adapter`, code SHA
  `276f509b...`.
- `gcd_integer` — canonical **v5**, stage `four-domain-adapter`, code SHA
  `998e42bd...`.
- `collatz_integer` — canonical **v5**, stage `four-domain-adapter`, code SHA
  `d774cbbf...`.
- Previous v4 entries are archived as `*_threedomain.json`; older generations
  (`*_multitool`, `*_tool_adapter`, teacher/rejected) remain as history.
- `src/atomzero/accepted_tools.json` bundles all four v5 tools; the product
  route supports time, date, GCD and Collatz prompt families, including integer
  result formatting.
- Real `/v1/agent/chat` endpoint tests pass for all four tools; holdout17–22
  route 100/100.

## Safety controls used

- Promotion was validated in a **staging registry/package** first; only a
  passing staging product gate was committed to the real product state.
- The final product gate ran through `final_fourdomain_product_gate.py` with
  `--require-stage four-domain-adapter --require-version 5`; failure would have
  triggered rollback.
- Gate and promotion are bound to the current loop hash, all holdout/discovery
  hashes, train-mix hash and adapter bundle hash (weights + config).
- The gate checks train-mix composition (750 rows, exact source counts) and
  rejects holdout22/discovery value leakage.

## Training

- Base `byjameson/atom-zero-1.5b`, initialized from and KL-regularized to the
  passing three-domain adapter; 500 steps, rank 32/alpha 64, lr 4e-5, KL beta
  0.2, seed 49, 4-bit.
- Final loss 0.029; 499,176 tokens.
- Adapter bundle SHA-256:
  `95a3be6a5448db8ba507a29e1f095460909c9a72354bba543f1eef90a320c227`.

## What is proven

- One adapter carries **four** tools and proposes each from its own prompt.
- All four proposals were accepted on the first attempt; hidden tests, fresh
  holdout19–22 reuse, gate-time sandbox re-run, locale check, v25
  non-regression, staging promotion and final product routing passed.
- The canonical product tools are the four-domain adapter's accepted code;
  previous generations are archived rather than lost.

## What is not proven

- The adapter was trained on curated tool-proposal data; it did not discover
  the need, choose the domains or invent the algorithms.
- Four narrow domains are not general tool synthesis. No fifth domain yet.
- Chat holdout14 was checked for over-routing only; it was not re-scored with
  the model for this branch. No release gate is claimed.
- 4.12.0 remains the public release; this branch did not publish a new version.

## Next branch

Validate Streamft's 14B streaming measurement on a host with enough RAM/page
file (the 7B profile and 1.5.2 prefetch are already public), and keep the
four-domain product evidence intact. A fifth domain or a release-gated Atom
Zero integration is a separate branch; only after that should the tool synthesis
claim broaden.

**Completed:** the fifth domain (Fibonacci) passed on 2026-12-13; see
`docs/PASS_SKILL_V26_FIVEDOMAIN.md`. One adapter now carries five tools.

**Completed:** Streamft 1.5.3 added shard-handle closing and measured a valid
14B run: **11.643 s/step**, 2.458 GB peak VRAM, 48/48 layers with LoRA
gradients (`docs/STREAMFT_14B_PROFILE.md`).

## Evidence

- `research/results/skill_v26_fourdomain_loop.json`
- `research/results/skill_v26_fourdomain_gate.json`
- `research/results/product_route_gate_fourdomain_staging.json`
- `research/results/product_route_gate_fourdomain_final.json`
- `data/tool_registry/` canonical v5 entries and archives
- `data/tool_registry_fourdomain/` scratch entries
- `data/skills_v26/holdout22.jsonl`, `collatz_discovery.jsonl`,
  `fourdomain_holdouts_manifest.json`
- `data/tool_adapter_v26_fourdomain/train_mix.jsonl`
- `docs/PREREG_SKILL_V26_FOURDOMAIN.md`
- `research/tool_loop_v26_fourdomain.py`,
  `research/skill_v26_fourdomain_gate.py`,
  `research/promote_fourdomain.py`,
  `research/final_fourdomain_product_gate.py`
