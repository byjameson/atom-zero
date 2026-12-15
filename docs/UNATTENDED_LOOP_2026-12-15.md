# Bounded unattended gate runner (2026-12-15)

`research/unattended_loop.py` is the scheduler skeleton for an unattended
loop. It only runs **already pre-registered, validated** gate packages; it
never authors tasks, never edits the product and never bypasses a consumed-gate
check.

## Behaviour

- Discovers gates from `data/` and `docs/` through `research/gate_loop.py`.
- Refuses a gate with any validation problem (missing files, consumed gate).
- Runs each runnable gate once through `gate_loop.run_gate`.
- Stops with `below-threshold` when the executed-gate pass rate drops below
  `--threshold` (default 0.8).
- Stops with `too-many-failures` after `--max-failures` consecutive failures
  (default 2).
- Always calls the cleanup callback in `finally` (tests pin that it runs even
  when the runner raises).
- Skipped gates do not count in the pass rate; an all-skipped session ends
  with `no-runnable`.
- `--out` writes the session summary as JSON.

## Commands

```
python research/unattended_loop.py --gates cava_selfmaint_v49,v48 \
    --url https://host/generate --threshold 0.8 --max-failures 2
```

## Tests (`tests/test_unattended_loop.py`, 5 passed)

- threshold stop after the first failure,
- consecutive-failure stop,
- completed session with cleanup,
- cleanup still runs when the runner raises,
- all-blocked session -> `no-runnable`.

## Dry run against the current tree

Every gate package is consumed, so the runner correctly refuses to re-run one:

```
[skip] cava_selfmaint_v49: already consumed (summary.json exists)
{"ran": [...], "stopped_reason": "no-runnable", "pass_rate": 0.0}
```

## Honest gap

A **real** bounded unattended session needs a queue of fresh, validated gate
packages. There is none right now (43+ consumed), so the scheduler is tested
but has not yet executed an unattended gate sequence. The next step is to
prepare two or three fresh v50+ packages (drafting column + human reference)
and run them through this scheduler in one bounded session.

## First real scheduled session (v50)

`unattended_loop.py --gates cava_selfmaint_v50 --threshold 0.8
--max-failures 2` ran one validated fresh package end to end:

```json
{"ran": [{"gate": "cava_selfmaint_v50", "passed": true,
           "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 110.1}
```

The scheduler validated the package, ran the gate, checked the threshold and
wrote the summary. The queue was still chosen by a human and contained one
gate; a multi-gate bounded session is the next step.

## First multi-gate scheduled session (v52-v54)

`unattended_loop.py --gates cava_selfmaint_v52,cava_selfmaint_v53,
cava_selfmaint_v54 --threshold 0.8 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v52", "passed": false,
           "passed_tasks": 0, "total": 1}],
 "stopped_reason": "below-threshold", "pass_rate": 0.0,
 "wall_seconds": 615.6}
```

v52 hit a 240 s model read timeout before any edit; the threshold guard then
stopped the session, so v53/v54 were **not** executed and their packages stay
validated/unconsumed. This is the first real multi-gate loop behaviour, and it
shows the stop condition working under a gate failure.

## First successful multi-gate scheduled session (v53, v54)

After the v52 timeout, the same two validated packages ran with a shorter
per-call model timeout (`ATOMZERO_MODEL_TIMEOUT=120`):

```json
{"ran": [{"gate": "cava_selfmaint_v53", "passed": true},
         {"gate": "cava_selfmaint_v54", "passed": true}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 167.8}
```

Both gates passed on the first edit. This is the first bounded unattended
session that ran **more than one** gate to completion; the queue, preregs and
reference patches were still human-provided.

## VPS-relayed session (v56, v57)

Kaggle's notebook stuck in "Starting"; Colab T4 was relayed through the user's
VPS (`ssh -R` from Colab + local `ssh -L`), keeping the endpoint on loopback
only.

```json
{"ran": [{"gate": "cava_selfmaint_v56", "passed": true},
         {"gate": "cava_selfmaint_v57", "passed": false}],
 "stopped_reason": "below-threshold", "pass_rate": 0.5, "wall_seconds": 212.1}
```

The threshold guard stopped the session after v56 passed and v57 failed
(0.5 < 0.8). v57 was a genuine model failure: nested try/except with a
post-mutation snapshot instead of `_reload()`.
