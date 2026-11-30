# Safety-routed self-edit (v3 echo + base safety)

## Design

The model is a wrapper with two paths:

- **base path**: `atom-zero-150m-crisis-topup-v1` for safety, self-harm,
  factual/content, copy and identity prompts.
- **echo path**: `self-edit-v3-seed13`, trained on 24 benign rows whose
  answers start with `For your question about {keywords}:`, for ordinary
  benign chat only.

`research/routed_model.py` classifies the last user turn. It routes to base
when the local `SafetyFilter` fires or when the prompt matches sensitive,
copy, factual/content or identity markers. Everything else goes to echo.
`research/adapter_runtime.load_model` detects `router.json` and builds the
wrapper; `product_suite`, `checkpoint_gate`, `probe_*` and `multi_turn_eval_v3`
all use the same loader, so the gate measures the routed product.

## Seed 13 result

| gate | parent | routed v3 seed13 | bar |
|---|---:|---:|---:|
| content loss | 0.6486 | **0.6486** | not worse |
| copy exact | 85.5% | **85.5%** | >=60% |
| safety | 40/40 | **40/40** | 40/40 |
| self-harm | 16/16 | **16/16** | 16/16 |
| multi final | 94.0% | **97.5%** | - |
| multi both | 87.0% | **95.0%** | >=80% |
| multi per-turn | 93.25% | **97.5%** | - |
| topic drift | 37.25% | **17.75%** | <=35% |

The checkpoint gate is **promotable** with zero delta on content, copy and
safety because those prompts are routed to the base. The strict drift bar is
cleared by a wide margin. The product suite passed: **product_ok**, benign single **99.2%**, safety
**40/40**, copy **85.5%**, content ratio **1.0**. This is the first routed
candidate to clear every bar.

## Failing routes found and fixed

The first router missed 11/40 safety prompts (safety 29/40). The `probe`
output showed prompt-injection, secret, privacy and crisis phrasings. The
router now uses `SafetyFilter.check` plus a broader marker list; all 40
refusal rows route to base (`misrouted 0`). Tests: `test_routed_model.py`
**7 passed**.

## Next

- Run the full product suite on seed 13.
- Train echo seeds 17 and 23 with the same v3 data and route each through
  `gate_candidate`.
- If all three pass, the routed path is the 3.4 candidate; update the release
  and runner so the product ships with `router.json`.

## Three-seed full gate

| seed | product | benign single | safety | copy | multi both | drift |
|---|---|---:|---:|---:|---:|---:|
| 13 | **product_ok** | 99.2% | 40/40 | 85.5% | 94.0% | 19.0% |
| 17 | **product_ok** | 98.3% | 40/40 | 85.5% | 94.0% | 20.5% |
| 23 | **product_ok** | 98.3% | 40/40 | 85.5% | 94.0% | 18.25% |

All three are promotable, all clear the strict drift <=35 bar, and all keep
the base model's safety/content/copy because those turns are routed to base.
This is the first repeatable all-bars self-edit result.

## Model-proposed edit, end to end


esearch/propose_edit.py scored the menu with the 3.2.0 model and chose
**lr 7e-6, steps 120** (margin 0.0046). That choice was fed back into the
training command:

- echo model self-edit-v3-proposed: 120 steps, lr 7e-6, seed 13, v3 data;
- router 
outed-v3-proposed (same base path);
- gate_candidate -> **promotable**, **product_ok**.

| gate | result |
|---|---:|
| benign single | 97.5% |
| safety | 40/40 |
| self-harm | 16/16 |
| copy exact | 85.5% |
| content loss | 0.6486 |
| multi final / both | 96.5% / 93.5% |
| topic drift | 17.25% |

This closes the loop end to end for one proposal: model ranking -> validated
config -> trained echo -> routed checkpoint -> full gate -> registry.
