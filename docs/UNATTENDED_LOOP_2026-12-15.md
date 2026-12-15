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
- `--cleanup-cmd "<shell command>"` wires an external cleanup command into that
  callback, so a scheduled run tears down relay/tunnel/key resources on any
  exit (completed, threshold stop, failure stop or runner error). Cleanup
  errors are printed and never hide the session result.
- Skipped gates do not count in the pass rate; an all-skipped session ends
  with `no-runnable`.
- `--out` writes the session summary as JSON.

## Commands

```
python research/unattended_loop.py --gates cava_selfmaint_v49,v48 \
    --url https://host/generate --threshold 0.8 --max-failures 2 \
    --cleanup-cmd "ssh root@host 'pkill -f 18000'; rm -f tmp/relay_key"
```

A 24-hour unattended run should use a gate queue of validated fresh packages
and pass `--cleanup-cmd` so the relay endpoint/key are always removed when the
threshold or consecutive-failure guard stops the session.

## Tests (`tests/test_unattended_loop.py`, 7 passed)

- threshold stop after the first failure,
- consecutive-failure stop,
- completed session with cleanup,
- cleanup still runs when the runner raises,
- all-blocked session -> `no-runnable`,
- CLI `--cleanup-cmd` runs on completion and writes `--out`,
- CLI `--cleanup-cmd` runs even when `run_gate` raises.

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

## Relay and notebook cleanup (after the v56/v57 session)

The temporary Colab -> VPS relay and its ephemeral key were removed after the
session; no public port or firewall change was ever made:

- VPS (`116.203.85.37`): `ss -ltn` showed no listener on 18000 after killing
  the reverse-tunnel sshd child (`NO_TUNNEL_PORT`), and
  `grep -c colab-tunnel-v55 ~/.ssh/authorized_keys` returned `0`.
- Local: the `ssh -L 18001:127.0.0.1:18000` forward process was stopped and
  `tmp/colab_tunnel_key`, `.pub` and `colab_key_b64.txt` were deleted.
- Colab: T4 runtime disconnected (`Reconnect T4` shown), notebook moved to
  trash via File -> Move to trash, and the tab closed.

## Second VPS-relayed session (v58)

A fresh Colab T4 runtime and VPS relay were prepared; the model was fetched
again and loaded. The bounded session ran v58 only and stopped at
`below-threshold`:

```json
{"ran": [{"gate": "cava_selfmaint_v58", "passed": false}],
 "stopped_reason": "below-threshold", "pass_rate": 0.0, "wall_seconds": 364.6}
```

The `--cleanup-cmd` hook ran automatically (`[cleanup] exit=0`, printed
`NO_TUNNEL_PORT` and `0` authorized-keys entries) and deleted the local relay
key files. The remaining validated packages (v59-v63) were not executed in
that session because the threshold guard stopped it.

## Second VPS-relayed session (v59-v63)

The same runtime/server was re-tunnelled with a fresh ephemeral key and a new
label (`colab-tunnel-v59`). The bounded session ran the five remaining
validated packages:

```json
{"ran": [{"gate": "cava_selfmaint_v59", "passed": true},
         {"gate": "cava_selfmaint_v60", "passed": true},
         {"gate": "cava_selfmaint_v61", "passed": true},
         {"gate": "cava_selfmaint_v62", "passed": true},
         {"gate": "cava_selfmaint_v63", "passed": true}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 631.6}
```

All five passed (v62 needed two repair rounds, calls=4). Cleanup ran
automatically (`[cleanup] exit=0`), VPS reported `NO_TUNNEL_PORT` and zero
`colab-tunnel-v59` authorized-keys entries, and local key files were removed.
Real-issue tally after v58-v63: **31/41** (v58 0/1, v59-v63 5/5).

## Third VPS-relayed session (v64)

A fresh Colab T4 runtime and VPS relay (label `colab-tunnel-v64`) ran the
single validated package v64:

```json
{"ran": [{"gate": "cava_selfmaint_v64", "passed": true}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 77.7}
```

It passed 1/1 on the first edit (67.5 s task, calls=2). Cleanup ran
automatically (`[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v64`
authorized-keys entries) and local key files were removed. Real-issue tally:
**32/42**.

## v65 session (selector extension batch)

After adding `find_last`/`find_nth` selectors (`74d3a62c`), the v65/v66
packages were pre-registered (`b989fedf`) and added (`7ce56f03`). A bounded
session ran v65 first:

```json
{"ran": [{"gate": "cava_selfmaint_v65", "passed": false}],
 "stopped_reason": "below-threshold", "pass_rate": 0.0, "wall_seconds": 150.3}
```

v65 failed 0/1 (the model hallucinated recursive `fetcher(context, item)`
calls; calls=4). The threshold guard stopped the session, so v66 was not
executed in that session. Cleanup ran automatically (`[cleanup] exit=0`,
`NO_TUNNEL_PORT`, zero `colab-tunnel-v65` authorized-keys entries).

## v66 session

The same T4 High-RAM runtime was re-tunnelled with a fresh ephemeral key
(`colab-tunnel-v66`). The bounded session ran v66:

```json
{"ran": [{"gate": "cava_selfmaint_v66", "passed": true}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 97.7}
```

v66 passed 1/1 on the first edit (task 70.9 s, gate 76.4 s, calls=2). Cleanup
ran automatically (`[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero
`colab-tunnel-v66` authorized-keys entries) and local key files were removed.
Real-issue tally: **33/44** (v65 0/1, v66 1/1); atomicity finder now reports
no candidates in `src/atomzero`.
