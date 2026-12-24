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

## Sessions v67-v74 (2026-12-16)

Five bounded unattended sessions ran through `research/unattended_loop.py`
against the VPS-relayed Colab T4 endpoint (Qwen2.5-Coder-14B-Instruct,
`ATOMZERO_MODEL_TIMEOUT=120`). Each package was validated
(`gate_author --verify`, `gate_loop --validate`, `verdict: ok`) before its
run.

| Session (JSON) | Gates run | Results | stopped_reason | Cleanup |
|---|---|---|---|---|
| v67-v68 (`tmp/unattended_v67_v74.json`) | v67, v68 | 1/2 gates (v67 1/1, v68 0/1), pass_rate 0.5, 175.9 s | below-threshold | `[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v68` keys, local keys removed |
| v69-v71 (`tmp/unattended_v69_v74.json`) | v69, v70, v71 | 1/3 gates (v69 1/1, v70 0/1, v71 0/1), pass_rate 0.3333, 301.9 s | below-threshold | `[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v68b` keys, local keys removed |
| v72-v77 (`tmp/unattended_v72_v77.json`) | v72 | 0/1, pass_rate 0.0, 129.0 s | below-threshold | `[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v72` keys; `tmp/colab_tunnel_key_v72b` retained |
| v73-v77 (`tmp/unattended_v73_v77.json`) | v73 | 0/1, pass_rate 0.0, 67.1 s | below-threshold | `[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v72` keys; key retained |
| v74-v77 (`tmp/unattended_v74_v77.json`) | v74 | 0/1, pass_rate 0.0, 112.6 s | below-threshold | `[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero `colab-tunnel-v72` keys; key retained |

Failure modes and endpoint issues:

- v68 (model failure): hallucinated `source['created']` instead of the
  existing local `value`; repair echoed the same block (`source` undefined).
- v70 (model failure): hallucinated `task["valid_from"]` instead of `raw`;
  region prompt omitted the `raw = ...` definition (NameError).
- v71 (model failure): used `timezone.utc` without importing `timezone`;
  repair echoed the same block (NameError).
- v72 (model failure): returned a top-level `def _format_timestamp` helper
  inside a region replacement block; the region validator rejected it twice
  and no edit was applied.
- v73 (endpoint failure): Colab T4 CUDA OOM while processing the edit prompt
  (93.81 MiB free on 14.56 GiB); edit and repair requests returned HTTP 500
  (the hardened server now returns HTTP 503 on OOM), no edit applied.
- v74 (model failure): imported `dateutil.parser` and called `isoparse`
  without catching invalid timestamps (`valid_from="not-a-date"` raised
  ValueError; 2/3 hidden tests passed); repair was a no-op.

The result docs note the Colab T4 runtime was kept warm for the
remaining-gate sessions (and torn down afterwards where noted). The
session-scoped local key `tmp/colab_tunnel_key_v72b` was retained only to
restart the relay for the v73/v74 sessions and is to be removed at final
teardown.

Real-issue tally after v74: **35/52** (v67 1/1 -> 34/45, v68 0/1 -> 34/46,
v69 1/1 -> 35/47, v70 0/1 -> 35/48, v71 0/1 -> 35/49, v72 0/1 -> 35/50,
v73 0/1 -> 35/51, v74 0/1 -> 35/52).

Every failed gate (v68, v70, v71, v72, v73, v74) had its human-reviewed
reference fix applied to the product with a regression test in
`tests/test_real_issue_regressions.py`. Those product fixes are recorded as
0/1 gate results and are **not** counted as gate passes.

Hardening timeline (2026-12-16):

- Runner compile check: repaired selector quoting in v72/v73/v75
  `run_gate.py` and made `gate_loop.validate()` compile runners/reference
  patches (`docs/GATE_LOOP_COMPILE_CHECK_2026-12-16.md`).
- After v72: helper-context hardening (`referenced_module_helpers`,
  `REGION_SYSTEM` forbids helper `def`s, targeted repair hint; see
  `docs/CAVA_AGENT_HELPER_CONTEXT_FIX_2026-12-16.md`).
- After v73: server prompt token caps, OOM -> HTTP 503, cache cleanup and a
  fresh runtime with `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`;
  agent repair-selector re-anchor (`lines:`), target-function graph, prompt
  budget caps and corrected previous-body label (see
  `docs/CAVA_AGENT_MEMORY_AND_REPAIR_FIX_2026-12-16.md`).
- After v74: contract restricts edits to existing/stdlib imports, and a
  repair hint is added when an applied edit still fails tests.

## Session v75-v77 (2026-12-16)

The Colab T4 runtime was kept warm and restarted fresh with the hardened
server code (`00c3de15`), `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`,
`/health` OK, and re-tunnelled through the VPS with the same session-scoped
key (`colab-tunnel-v72`). The bounded session ran v75, v76, v77 with
`--threshold 0 --max-failures 2` so all three validated packages executed
(`ATOMZERO_MODEL_TIMEOUT=120`):

```json
{"ran": [{"gate": "cava_selfmaint_v75", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v76", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v77", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 626.3}
```

- v75: **1/1 PASS** (task 100.8 s, calls 2, edit steps 1); model fix replaced
  the `WeeklyReportArchive.list` `sort_key` return with UTC-instant
  `datetime.fromisoformat` + `-inf` invalid/missing mapping; both hidden tests
  passed.
- v76: **0/1** endpoint failure (task 438.5 s, calls 1, edit steps 2): the
  edit request timed out (`RuntimeError: model request failed: timed out`)
  after two 120 s attempts while the server was still generating up to 2048
  tokens, and the repair request arriving while that generation was still
  active received HTTP 503 (CUDA OOM). No edit was applied (`diff_lines: 0`).
- v77: **1/1 PASS** (task 62.7 s, calls 2, edit steps 1); model fix added the
  missing `.astimezone()` in `freshness._resolve_now`; both hidden tests
  passed.

Cleanup ran at session end (`[cleanup] exit=0`, `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys); `tmp/colab_tunnel_key_v72b` remains for the next
relay restart. Real-issue tally after v77: **37/55** (v75 1/1 -> 36/53, v76
0/1 -> 36/54, v77 1/1 -> 37/55). Human-reviewed reference fixes for v75, v76
and v77 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (v76's fix is recorded as 0/1, not a
gate pass).

After the v76 endpoint failure the server was hardened further:
`MAX_PROMPT_TOKENS=3072` (2048 head / 1024 tail), `MAX_NEW_TOKENS=1024` to
finish within the 120 s client timeout, and a `threading.Lock` serializing
`/generate` to prevent concurrent-generation OOM. This hardening applies to
the next session (v78+); v75-v77 gates are consumed.

## Session v78-v83 (2026-12-16)

After restarting the Colab T4 endpoint fresh with the `f30bb123` server
(`MAX_PROMPT_TOKENS=3072`, `MAX_NEW_TOKENS=1024`, generation lock) and
re-tunnelling through the VPS with the same session key, the bounded session
ran v78, v79, v80, v81, v82, v83 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v78", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v79", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v80", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v81", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v82", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "too-many-failures", "pass_rate": 0.4, "wall_seconds": 1545.8}
```

- v78: **0/1** model failure (task 116.0 s, calls 3, edit steps 2): first edit
  applied but did not handle invalid/missing `exported_at`; hidden 1/2; repair
  returned a helper `def`, rejected by the region validator.
- v79: **1/1 PASS** via repair after one timeout (task 510.5 s, calls 2).
- v80: **1/1 PASS** via repair after one timeout (task 473.0 s, calls 2).
- v81: **0/1** model failure (task 98.0 s, calls 3, edit steps 2): first edit
  applied but did not catch invalid `valid_from`; hidden 1/2; repair returned
  `def parse_valid_from`, rejected by the region validator.
- v82: **0/1** model+timeout (task 304.8 s, calls 2, edit steps 2): first edit
  applied but invalid `valid_from` raised `ValueError`; hidden 1/2; repair
  request timed out and applied no new block.
- v83: not executed because two consecutive failures (v81, v82) stopped the
  session; still validated and unconsumed.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v82: **39/60**
(v78 0/1 -> 37/56, v79 1/1 -> 38/57, v80 1/1 -> 39/58, v81 0/1 -> 39/59,
v82 0/1 -> 39/60). Human-reviewed reference fixes for v78-v82 were applied to
product with regression tests in `tests/test_real_issue_regressions.py` (v78,
v81 and v82 fixes are recorded as 0/1, not gate passes).

After the v79/v80 timeouts and v82 timeout, hardening for the next session:
`MAX_NEW_TOKENS=512`, `_inputs` inside try/finally cleanup, `RuntimeError`
CUDA-OOM -> 503; agent `MODEL_ATTEMPTS=1`, explicit no-`def`/no-helper repair
hint, full hidden tests up to 3000 chars in prompt, graph 1200 and previous
1600 caps. See `docs/CAVA_AGENT_MEMORY_AND_REPAIR_FIX_2026-12-16.md`.

## Session v83-v86 (2026-12-16)

After the Colab runtime had reset, the endpoint was restarted from the
hardened `8c6e2230` server (`MAX_NEW_TOKENS=512`, 3072 prompt-token cap,
generation lock) after reinstalling `bitsandbytes>=0.46.1`; the fresh model
download completed and `/health` returned OK. With the local `18001 -> VPS
18000 -> Colab 8000` tunnel up, the bounded session ran v83, v84, v85, v86
with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v83", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v84", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v85", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v86", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.75, "wall_seconds": 396.5}
```

- v83: **0/1** model failure (task 167.7 s, calls 3, edit steps 2): first edit
  replaced the return with `datetime.fromisoformat(candidate)` but did not
  import `datetime` (`NameError`; hidden 0/2) and left the preceding
  `candidate = created.strip()[:10]` truncation in place; the repair returned
  the identical block (`ValueError: edit produced no change`).
- v84: **1/1 PASS** (task 72.6 s, calls 2, edit steps 1): `largest` sort key
  parses `exported_at` with Z/z normalization, UTC-naive handling and
  `-inf` invalid fallback.
- v85: **1/1 PASS** (task 65.6 s, calls 2, edit steps 1): `_resolve_now`
  aware datetime branch returns `now.astimezone().date()`.
- v86: **1/1 PASS** (task 58.2 s, calls 2, edit steps 1): `TagClassifier`
  deep-copies `examples`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v86: **42/64**
(v83 0/1 -> 39/61, v84 1/1 -> 40/62, v85 1/1 -> 41/63, v86 1/1 ->
42/64).
Human-reviewed reference fixes for v83-v86 were applied to product with
regression tests in `tests/test_real_issue_regressions.py` (v83 is recorded as
0/1, not a gate pass). Targeted regression run: 157 passed.

## Session v87-v89 (2026-12-16)

After the Colab tunnel was re-established through the VPS (`/health` OK) with
the same session key, the bounded session ran v87, v88, v89 with
`--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v87", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v88", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v89", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 251.4}
```

- v87: **1/1 PASS** (task 66.0 s, calls 2, edit steps 1): `_parse_due_date`
  parses through `_parse_datetime(text)` first and returns `parsed.date()` for
  offset/Z strings.
- v88: **1/1 PASS** (task 61.1 s, calls 2, edit steps 1): `_today_from_now`
  aware datetime branch normalizes with `astimezone()` before formatting.
- v89: **1/1 PASS** (task 99.6 s, calls 2, edit steps 1): `task_tag_audit_view`
  generated stamp converts aware `now` with `astimezone()` before formatting.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v89: **45/67**
(v87 1/1 -> 43/65, v88 1/1 -> 44/66, v89 1/1 -> 45/67). Human-reviewed
reference fixes for v87-v89 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (132 targeted tests passed).

## Session v90-v92 (2026-12-16)

After re-establishing the tunnel with the session key and confirming `/health`
OK, the bounded session ran v90, v91, v92 with `--threshold 0
--max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v90", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v91", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v92", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 279.6}
```

- v90: **1/1 PASS** (task 58.0 s, calls 2, edit steps 1): `parse_date` aware
  datetime branch normalizes with `astimezone()`.
- v91: **1/1 PASS** (task 89.8 s, calls 2, edit steps 1): `task_tag_view`
  generated stamp converts aware datetimes with `astimezone()`.
- v92: **0/1** model failure (task 107.8 s, calls 3, edit steps 2): both edit
  and repair dropped the default `str(now or time.strftime(...))` branch,
  failing the preserved-token check (`time` missing); `diff_lines: 0`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v92: **47/70**
(v90 1/1 -> 46/68, v91 1/1 -> 47/69, v92 0/1 -> 47/70). Human-reviewed
reference fixes for v90-v92 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (132 targeted tests passed).

## Session v93-v95 (2026-12-16)

After re-establishing the tunnel with the session key and confirming `/health`
OK, the bounded session ran v93, v94, v95 with `--threshold 0
--max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v93", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v94", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v95", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 397.2}
```

- v93: **0/1** model failure (task 150.2 s, calls 3, edit steps 2): first edit
  added `or quote is not None` to the outer scan condition without
  initializing `quote`, causing `UnboundLocalError`; repair returned the same
  block (`ValueError: edit produced no change`).
- v94: **1/1 PASS** (task 63.2 s, calls 2, edit steps 1): `_facts` city capture
  trimmed at the first sentence period before `_clean`.
- v95: **1/1 PASS** (task 159.7 s, calls 2, edit steps 1): `extract_timeline`
  dedup key includes page and section provenance.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v95: **49/73**
(v93 0/1 -> 47/71, v94 1/1 -> 48/72, v95 1/1 -> 49/73). Human-reviewed
reference fixes for v93-v95 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (144 targeted tests passed).

## Session v96-v98 (2026-12-16)

After the Colab runtime reset and a fresh model download, the tunnel was
re-established and the bounded session ran v96, v97, v98 with
`--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v96", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v97", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v98", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 1.0, "wall_seconds": 339.2}
```

- v96: **1/1 PASS** (task 110.2 s, calls 2, edit steps 1): `build_briefing`
  aware stamp uses `astimezone()`.
- v97: **1/1 PASS** (task 103.9 s, calls 2, edit steps 1): `build_weekly_review`
  aware stamp uses `astimezone()`.
- v98: **1/1 PASS** (task 94.2 s, calls 2, edit steps 1): `_simple` defaults a
  missing `line` to `0` instead of emitting `None`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v98: **52/76**
(v96 50/74, v97 51/75, v98 52/76). Human-reviewed reference fixes for v96-v98
were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (128 targeted tests passed).

## Session v99-v101 (2026-12-16)

After a fresh tunnel restart the bounded session ran v99, v100, v101 with
`--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v99", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v100", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v101", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "too-many-failures", "pass_rate": 0.3333, "wall_seconds": 508.6}
```

- v99: **1/1 PASS** (task 79.2 s, calls 2, edit steps 1): `_render` prints
  `len(report["changes"]["changed"])` instead of the boolean summary flag.
- v100: **0/1** model failure (task 162.8 s, calls 3, edit steps 2): first edit
  called nonexistent `value.isfinite()`; repair returned prompt text and
  unparseable fences.
- v101: **0/1** model failure (task 241.0 s, calls 4, edit steps 2): first edit
  dropped the provenance `for field` loop (preserve rejection); repair kept
  defaults so verified metadata never refreshed; second repair was empty.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v101: **53/79**
(v99 1/1 -> 53/77, v100 0/1 -> 53/78, v101 0/1 -> 53/79). Human-reviewed
reference fixes for v99-v101 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (178 targeted tests passed).

## Session v102-v104 (2026-12-16)

After a fresh tunnel restart the bounded session ran v102, v103, v104 with
`--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v102", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v103", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v104", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.3333, "wall_seconds": 573.9}
```

- v102: **0/1** model failure (task 276.8 s, calls 3, edit steps 2): both model
  outputs were long runs of empty fenced blocks, rejected as empty region
  blocks; `diff_lines: 0`.
- v103: **1/1 PASS** (task 79.5 s, calls 2, edit steps 1): sampled verifier
  candidates keep their adapter source label.
- v104: **0/1** model failure (task 191.6 s, calls 3, edit steps 2): both edit
  and repair dropped `uses_previous`, failing the preserve check;
  `diff_lines: 0`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v104: **54/82**
(v102 0/1 -> 53/80, v103 1/1 -> 54/81, v104 0/1 -> 54/82). Human-reviewed
reference fixes for v102-v104 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (198 targeted tests passed).

Queue status and constraints:

- After v104, v105-v107 candidates were prepared, pre-registered, validated
  and consumed in the next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v105-v107 (2026-12-16)

After a fresh tunnel restart the bounded session ran v105, v106, v107 with
`--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v105", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v106", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v107", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 540.1}
```

- v105: **1/1 PASS** (task 82.0 s, calls 2, edit steps 1): `_with_opener` uses
  a whole-word opener match (`Sure` no longer matches `Surely`).
- v106: **1/1 PASS** (task 154.0 s, calls 2, edit steps 1): `date_matches`
  validates real calendar dates via `datetime.date`, rejecting `2024-02-31`
  and friends.
- v107: **0/1** model failure (task 279.1 s, calls 3, edit steps 2): both
  outputs were long runs of empty fenced blocks, rejected as empty region
  blocks; `diff_lines: 0`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v107: **56/85**
(v105 1/1 -> 55/83, v106 1/1 -> 56/84, v107 0/1 -> 56/85). Human-reviewed
reference fixes for v105-v107 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (150 targeted tests passed).

Queue status and constraints:

- After v107, v108-v110 candidates were prepared, pre-registered, validated
  and consumed in the next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v108-v110 (2026-12-16)

After the Colab runtime reset and model re-download, the bounded session ran
v108, v109, v110 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v108", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v109", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v110", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 505.3}
```

- v108: **1/1 PASS** (task 93.2 s, calls 2, edit steps 1): `plan_audit.main`
  wraps plan loading in `try/except (OSError, ValueError)` and returns 2 with
  an `atomzero-plan:` stderr line.
- v109: **1/1 PASS** (task 86.3 s, calls 2, edit steps 1):
  `strip_query_stopwords` uses `turkish_lower(word)` so uppercase Turkish
  stopwords are dropped.
- v110: **0/1** model failure (task 294.2 s, calls 3, edit steps 2): both
  outputs were long runs of empty fenced blocks, rejected as empty region
  blocks; `diff_lines: 0`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v110: **58/88**
(v108 1/1 -> 57/86, v109 1/1 -> 58/87, v110 0/1 -> 58/88). Human-reviewed
reference fixes for v108-v110 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (132 targeted tests passed).

Queue status and constraints:

- After v110, v111-v113 candidates were pre-registered and consumed in the
  next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v111-v113 (2026-12-16)

The bounded session ran v111, v112, v113 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v111", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v112", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v113", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.3333, "wall_seconds": 392.1}
```

- v111: **0/1** model failure (task 94.1 s, calls 3, edit steps 2): first edit
  fixed long truncation but always appended `?` (`What is X??`); repair made
  no change (`ValueError: edit produced no change`).
- v112: **1/1 PASS** (task 88.3 s, calls 2, edit steps 1): `extract_relations`
  clamps `limit` to 5000.
- v113: **0/1** model failure (task 183.9 s, calls 3, edit steps 2): first edit
  added a second scan without removing the append effect on `sources`, so
  `sources` duplicated entries (4 instead of 2); repair made no change
  (`ValueError: edit produced no change`).

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v113: **59/91**
(v111 0/1 -> 58/89, v112 1/1 -> 59/90, v113 0/1 -> 59/91).
Human-reviewed reference fixes for v111-v113 were applied to product with
regression tests in `tests/test_real_issue_regressions.py` (116 targeted tests
passed).

Queue status and constraints:

- After v113, v114-v116 candidates were pre-registered and consumed in the
  next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v114-v116 (2026-12-16)

The bounded session ran v114, v115, v116 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v114", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v115", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v116", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 368.1}
```

- v114: **1/1 PASS** (task 82.0 s, calls 2, edit steps 1): `cluster_claims`
  checks `_compatible` against every claim in the cluster.
- v115: **0/1** model failure (task 158.3 s, calls 3, edit steps 2): the model
  defined a nested helper function inside the selected region and the repair
  repeated it (`region block must contain statements, not a full
  function/class`); `diff_lines: 0`.
- v116: **1/1 PASS** (task 96.0 s, calls 2, edit steps 1): `date_offset`
  clamps the day delta before constructing `timedelta`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v116: **61/94**
(v114 1/1 -> 60/92, v115 0/1 -> 60/93, v116 1/1 -> 61/94). Human-reviewed
reference fixes for v114-v116 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (150 targeted tests passed).

Queue status and constraints:

- After v116, v117-v119 candidates were pre-registered and consumed in the
  next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v117-v119 (2026-12-16)

The bounded session ran v117, v118, v119 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v117", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v118", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v119", "passed": true, "passed_tasks": 1, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 466.9}
```

- v117: **0/1** model failure (task 270.2 s, calls 3, edit steps 2): both
  edits dropped preserved tokens (`MAX_BYTES`, `ValueError`, `raw`) and were
  rejected by the collateral-change guard; `diff_lines: 0`.
- v118: **1/1 PASS** (task 87.9 s, calls 2, edit steps 1): `evidence_files`
  strips only a leading `./` and keeps hidden-name and `../` prefixes.
- v119: **1/1 PASS** (task 76.0 s, calls 2, edit steps 1): import failures
  fall back to the rules `SafetyFilter`.

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v119: **63/97**
(v117 0/1 -> 61/95, v118 1/1 -> 62/96, v119 1/1 -> 63/97). Human-reviewed
reference fixes for v117-v119 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (124 targeted tests passed).

Queue status and constraints:

- After v119, v120-v122 candidates were pre-registered and consumed in the
  next session.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v120-v122 (2026-12-16)

The bounded session ran v120, v121, v122 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v120", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v121", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v122", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.6667, "wall_seconds": 669.9}
```

- v120: **1/1 PASS** (task 80.7 s, calls 2, edit steps 1): `_ast_code_findings`
  reads `func.value` only for attribute calls, so bare `now()`/`today()` no
  longer abort `audit_tree`.
- v121: **1/1 PASS** (task 273.8 s, calls 3, edit steps 1): the dead
  `str(folder)` guard is replaced by a raw directory check; first edit was an
  empty region block, the repair applied.
- v122: **0/1** model failure (task 289.1 s, calls 3, edit steps 2): both edit
  and repair produced empty region blocks (`diff_lines: 0`).

Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
`colab-tunnel-v72` keys after cleanup). Real-issue tally after v122: **65/100**
(v120 1/1 -> 64/98, v121 1/1 -> 65/99, v122 0/1 -> 65/100). Human-reviewed
reference fixes for v120-v122 were applied to product with regression tests in
`tests/test_real_issue_regressions.py` (156 targeted tests passed).

Queue status and constraints:

- After v122, there is no validated unconsumed gate package; v123+ candidates
  are being prepared in `tmp/prepared_next_gates_v123plus/` and must be
  pre-registered before packaging.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v123-v125 (2026-12-16)

The bounded session ran v123, v124, v125 with `--threshold 0 --max-failures 2`.
The local harness cap (600 s) ended the first loop while v125 was still
generating, so v125 was relaunched on its own; both runs are recorded.

```json
{"ran": [{"gate": "cava_selfmaint_v123", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v124", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "local harness timeout at 600 s while v125 generated",
 "pass_rate": 0.5, "wall_seconds": 393.8}
```

```json
{"ran": [{"gate": "cava_selfmaint_v125", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.0, "wall_seconds": 423.0}
```

- v123: **1/1 PASS** (task 89.5 s, calls 2, edit steps 1, diff 35 lines):
  baseline `3 failed, 3 passed` (`below_threshold` instead of `no_profile`);
  the edit block carried fenced-code noise, the harness resolved the selected
  statement and the hidden suite reported `6 passed`.
- v124: **0/1** model failure (task 296.0 s, calls 1 plus two failed requests,
  edit steps 2, diff 0): baseline showed `IndexError: no such group` for the
  single-group `parts each` frame; both the edit and the single repair request
  ended with `RuntimeError: model request failed: timed out`.
- v125: **0/1** model failure (task 335.3 s, calls 3, edit steps 2, diff 17):
  the first edit was an empty region block; the repair applied a summary that
  used an undefined `unchanged` name (`NameError` at `version_diff.py:100`) and
  the second repair request timed out.
- Model endpoint: the earlier Colab runtime had been reclaimed and its tab was
  gone. A durable notebook `kaggle/cava_14b_server_colab.ipynb` (setup, server,
  keygen, reverse tunnel, health wait) was added, a fresh T4 runtime was
  started, the ephemeral key label `colab-tunnel-v73` was added to the VPS
  `authorized_keys`, and the local `-L 18001:127.0.0.1:18000` forward was
  re-established. Preflight `/health` and one `/generate` (7.6 s) succeeded
  before the session.
- The session's `--cleanup-cmd` did not run because the first loop was killed;
  the tunnel was cleaned up manually afterwards.

Real-issue tally after v125: **66/103** (v123 1/1 -> 66/101, v124 0/1 ->
66/102, v125 0/1 -> 66/103). Human-reviewed reference fixes for v123-v125 were
applied to product with regression tests in
`tests/test_real_issue_regressions.py` (132 targeted tests passed with
`tests/test_version_diff.py`).

Queue status and constraints:

- No validated unconsumed gate package remains after v125; the next batch must
  be prepared, pre-registered and validated before any run.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v126-v128 (2026-12-16)

The bounded session ran v126 and v127 with `--threshold 0 --max-failures 2`;
it stopped after two consecutive failures, so v128 was not run in that loop.
v128 was relaunched alone afterwards and also failed. All three packages are
consumed.

```json
{"ran": [{"gate": "cava_selfmaint_v126", "passed": false, "passed_tasks": 0, "total": 1},
         {"gate": "cava_selfmaint_v127", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "too-many-failures", "pass_rate": 0.0, "wall_seconds": 460.7}
```

- v126: **0/1** model failure (task 287.6 s, calls 3, edit steps 2, diff 13):
  the edit used `form in low.split()`; punctuation-attached words no longer
  match and the repair was rejected as a no-op.
- v127: **0/1** model failure (task 157.3 s, calls 3, edit steps 2, diff 18):
  the edit called `delta.squeeze(1)` on an already 1-D delta
  (`IndexError` at `lora.py:469`) and duplicated the zeroing block; the repair
  was rejected as a no-op.
- v128 (relaunched alone): **0/1** model failure (task 116.0 s, calls 3, edit
  steps 2, diff 13): the edit kept only `if chosen < len(flat):`, so both the
  de-duplicated case and the genuine repair were attributed to `format`; the
  repair was rejected as a no-op.

```json
{"ran": [{"gate": "cava_selfmaint_v128", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.0, "wall_seconds": 133.6}
```

- Model endpoint: the durable `kaggle/cava_14b_server_colab.ipynb` was opened in
  the main Chrome, a fresh T4 runtime was connected, the ephemeral
  `colab-tunnel-v73` key was added to the VPS `authorized_keys`, the reverse
  tunnel on VPS 18000 and the local `-L 18001:127.0.0.1:18000` forward were
  established, and `/health` plus one `/generate` (`OK`) succeeded before the
  session.
- Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
  `colab-tunnel-v73` keys).

Real-issue tally after v128: **66/106** (v126 0/1 -> 66/104, v127 0/1 ->
66/105, v128 0/1 -> 66/106). Human-reviewed reference fixes for v126-v128 were
applied to product with regression tests in
`tests/test_real_issue_regressions.py` (3 targeted tests passed; 31 related
tests passed with `tests/test_verifier_pipeline.py`, `tests/test_qkv_lora.py`,
`tests/test_lora_attn.py`, `tests/test_instruction_rejection.py`).

Queue status and constraints:

- No validated unconsumed gate package remains after v128; the next batch must
  be prepared, pre-registered and validated before any run.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v129-v131 (2026-12-16)

The bounded session ran v129 first with `--threshold 0 --max-failures 2`. The
model endpoint was lost during v129 (connection reset), so the session ended;
v130 and v131 were not run and stay unconsumed.

```json
{"ran": [{"gate": "cava_selfmaint_v129", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "endpoint connection reset after v129", "pass_rate": 0.0, "wall_seconds": 42.7}
```

- v129: **0/1** endpoint failure (task 35.4 s, calls 1, edit steps 2, diff 0):
  baseline was the expected `1 failed, 1 passed`; the plan, edit and repair
  requests all failed with `[WinError 10054]` and no region block was applied.
- Model endpoint: the durable notebook was opened in the main Chrome, a fresh
  T4 runtime was connected, the ephemeral `colab-tunnel-v73` key was added to
  the VPS, the reverse tunnel and local forward were established, and
  `/health` succeeded before the session.
- Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
  `colab-tunnel-v73` keys).

Real-issue tally after v129: **66/107** (v129 0/1). The v129 reference fix was
applied to product with regression test
`test_memory_ledger_verify_reports_non_object_line`.

Queue status and constraints:

- v130 (`memory_ledger_read_non_object_line`) and v131
  (`chat_human_fact_question_answer`) were pre-registered, validated and
  unconsumed (base `03d21a41`); both were consumed in the next session below.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v130-v131 (2026-12-16)

The bounded session ran v130 and v131 with `--threshold 0 --max-failures 2`:

```json
{"ran": [{"gate": "cava_selfmaint_v130", "passed": true, "passed_tasks": 1, "total": 1},
         {"gate": "cava_selfmaint_v131", "passed": false, "passed_tasks": 0, "total": 1}],
 "stopped_reason": "completed", "pass_rate": 0.5, "wall_seconds": 381.2}
```

- v130: **1/1 PASS** (task 76.0 s, calls 2, edit steps 1, diff 16): the edit
  added an `isinstance(event, dict)` guard that raises `MemoryLedgerError` for
  a non-object line; hidden suite `2 passed`.
- v131: **0/1** model failure (task 279.2 s, calls 3, edit steps 2, diff 0):
  both the edit and the repair request returned empty region blocks.
- Model endpoint: the durable notebook was reopened in the main Chrome, a
  fresh T4 runtime was connected, a new ephemeral `colab-tunnel-v73` key was
  added to the VPS, the reverse tunnel and local forward were established and
  `/health` succeeded before the session. The agent tab was kept alive with
  periodic reads during the long model load.
- Cleanup ran at session end (`[cleanup] exit=0`, VPS `NO_TUNNEL_PORT`, zero
  `colab-tunnel-v73` keys).

Real-issue tally after v131: **67/109** (v130 1/1 -> 67/108, v131 0/1 ->
67/109). Reference fixes for v130-v131 were applied to product with regression
tests in `tests/test_real_issue_regressions.py` (14 targeted tests passed with
`tests/test_memory_ledger.py` and `tests/test_chat_human.py`).

Queue status and constraints:

- No validated unconsumed gate package remains after v131; the next batch must
  be prepared, pre-registered and validated before any run.
- No ASI/RSI, capability or Terminal-Bench claim follows from these results;
  consumed tasks are not reused; every gate requires base-fail/reference-pass
  on frozen data.

## Session v132-v150 (2026-12-17, Colab T4)

The 19-package queue was run on a Colab T4 endpoint relayed through the VPS
(`--threshold 0 --max-failures 2`), in four chunks so the endpoint stayed in
use. Results:

| gate | result | note |
|---|---|---|
| v132 | **1/1 PASS** | 109.6 s, calls 2, edits 1, diff 16 |
| v133-v137 | 0/1 | model failures, tasks consumed |
| v138 | **1/1 PASS** | |
| v139-v142 | 0/1 | model failures, tasks consumed |
| **v143-v148** | **1/1 PASS** | all six passed on a second T4 session |
| v149 | 0/1 | model failure |
| v150 | 0/1 | model failure |

Real-issue tally: **67/109 -> 75/128** (19 gates run: 8 passed, 11 failed).
A later packaged gate, v151 (`knowledge_graph_connections_window`), then failed
(0/1) on a fresh Colab T4 session: **75/129**. v152
(`agent_bridge_stdout_encoding`) passed (1/1) on a Cloudflare-tunneled
Colab T4 session: **76/130**. v153 (`citation_gate_metadata_copy`) passed
(1/1) on the same setup: **77/131**, and v154
(`citation_gate_monotone_calibration`) passed (1/1) too: **78/132**. v155
(`sandbox_env_credentials`) then failed (0/1): **78/133**. v156
(`scoreboard_aisc_summary_total`) passed (1/1): **79/134**. v157
(`teacher_verification_stdin_bom`) passed (1/1): **80/135**. v158
(`teacher_provider_content_type`) failed (0/1): **80/136**. v159
(`plan_audit_limit_before_filter`) passed (1/1): **81/137**. v160
(`expert_router_code_intent`) failed (0/1): **81/138**. v161
(`expert_router_math_tiebreak`) passed (1/1): **82/139**. v162
(`routed_decode_failure_uses_base`) passed (1/1): **83/140**. v163
(`rerank_idiom_not_refusal`) passed (1/1): **84/141**. v164
(`hard_harm_awareness_not_harm`) failed (0/1): **84/142**. v165
(`routed_identity_over_support`) passed (1/1): **86/144**. v167
(`defect_scan_group1_reads`) failed (0/1): **86/145**. v168
(`timeline_abbreviated_month`) passed (1/1): **87/146**. v169
(`timeline_year_with_full_date`) failed (0/1): **87/147**. v170
(`relations_path_per_type`) passed (1/1): **88/148**. v171
(`proactive_ack_pending_reason`) failed (0/1): **88/149**. v172
(`defect_scan_negative_none_keys`) failed (0/1): **88/150**. v173
(`relations_source_window`) failed (0/1): **88/151**. v174
(`contradictions_long_number`) failed (0/1): **88/152**. v175
(`calibrate_predict_finite`) passed (1/1): **89/153**. v176
(`calibrate_numpy_fit`) passed (1/1): **90/154**. v177
(`calibrate_threshold_candidates`) failed (0/1): **90/155**. v178
(`contradictions_negative_sign`) failed (0/1): **90/156**. v179
(`contradictions_all_sources_max_claims`) failed (0/1): **90/157**. v180
(`calibrate_mapping_validation`) failed (0/1): **90/158**. v181
(`conversation_memory_cancel_target_type`) failed (0/1): **90/159**. v182
(`agent_runner_empty_command`) failed (0/1): **90/160**. v183
(`calibrate_threshold_report_validation`) passed (1/1): **91/161**. v184
(`contradictions_measure_conflict_guard`) failed (0/1): **91/162**. v185
(`relations_long_source_scan`) failed (0/1): **91/163**. v186
(`proactive_build_candidate_ack`) failed (0/1): **91/164**. v187
(`conversation_memory_add_record_value`) failed (0/1): **91/165**. v188
(`doc_memory_sync_stale_duplicate`) failed (0/1): **91/166**. v189
(`skills_boolean_skill_error`) passed (1/1): **92/167**. v190
(`agent_runner_packet_allowed_files`) passed (1/1): **93/168**. v191
(`doc_memory_retrieval_confidence_finite`) failed (0/1): **93/169**. v192
(`agent_runtime_calculate_result_bounds`) failed (0/1): **93/170**. v193
(`doc_ingest_markdown_heading_only`) passed (1/1): **94/171**. v194
(`memory_ledger_read_filter_validation`) failed (0/1): **94/172**. v195
(`doc_memory_kind_document_filter`) failed (0/1): **94/173**. v196
(`timeline_long_source_scan`) failed (0/1): **94/174**. v197
(`doc_memory_sha_hex_validation`) passed (1/1): **95/175**. v198
(`contradictions_extract_claims_late_source`) failed (0/1): **95/176**. v199
(`calibrate_threshold_precision`) passed (1/1): **96/177**. v200
(`calibrate_explicit_falsy_mapping`) failed (0/1): **96/178**. v201
(`skills_provider_empty_exception`) failed (0/1): **96/179**. v202
(`conversation_memory_lexical_no_match_fallback`) passed (1/1): **97/180**. v203
(`improvement_render_plan_large_priority`) passed (1/1): **98/181**. v204
(`calibrate_recommend_threshold_bounds`) failed (0/1): **98/182**. v205
(`skills_validate_name_type`) passed (1/1): **99/183**. v206
(`doc_memory_dedupe_stopword_limit`) failed (0/1): **99/184**. v207
(`improvement_verify_ledger_int_version`) passed (1/1): **100/185**. v208
(`defect_scan_duplicate_dict_constant_keys`) failed (0/1): **100/186**.
(`skills_validate_recipe_name_type`) failed (0/1): **100/187**.
(`doc_memory_diverse_hits_limit`) passed (1/1): **101/188**.
(`memory_ledger_read_limit`) passed (1/1): **102/189**.
(`knowledge_gaps_clean_query_type`) passed (1/1): **103/190**.
(`weekly_reports_load_entry_validation`) failed (0/1): **103/191**.
(`curiosity_propose_nonpositive_limit`) passed (1/1): **104/192**.
(`feedback_rating_integer_validation`) failed (0/1): **104/193**.
(`teacher_notes_metadata_type_validation`) failed (0/1): **104/194**.
(`answerability_profile_finite_values`) failed (0/1): **104/195**.
(`memory_extractor_nonfinite_confidence`) failed (0/1): **104/196**.
(`research_queue_clean_pages_integer_type`) failed (0/1): **104/197**.
(`scoreboard_stamp_timestamp_validation`) failed (0/1): **104/198**.
(`tool_registry_entry_type_validation`) failed (0/1): **104/199**.
(`jobs_reserved_device_path_validation`) failed (0/1): **104/200**.
(`copy_router_pair_content_detection`) failed (0/1): **104/201**.
(`evaluation_archive_ok_boolean_validation`) failed (0/1): **104/202**.
(`agent_bridge_action_field_types`) passed (1/1): **105/203**.
(`adapter_promote_gate_thresholds`) failed (0/1): **105/204**.
(`tool_planner_plan_atomicity`) failed (0/1): **105/205**.
(`escalation_event_version_integer`) passed (1/1): **106/206**.
(`priority_due_bucket_timezone`) passed (1/1): **107/207**.
(`identity_router_single_message_dict`) passed (1/1): **108/208**.
(`agent_session_plan_runs_limit`) passed (1/1): **109/209**.
(`claims_link_evidence_finite_threshold`) failed (0/1): **109/210**.
(`context_budget_plan_bounds`) failed (0/1): **109/211**.
(`wikipedia_research_limit_bounds`) failed (0/1): **109/212**.
(`chat_prompt_nested_markers`) passed (1/1): **110/213**.
(`instruction_repair_sentence_boundaries`) failed (0/1): **110/214**.
(`normalize_messages_top_level`) failed (0/1): **110/215**.
(`quickstart_reset_ordering`) failed (0/1): **110/216**.
(`chat_benign_device_grief`) failed (0/1): **110/217**.
(`reliability_rounded_status`) failed (0/1): **110/218**.
(`doctor_docs_index_mutation`) failed (0/1): **110/219**.
(`growth_report_jsonl_separators`) failed (0/1): **110/220**.
(`jepa_ema_update_shapes`) failed (0/1): **110/221**.
(`chat_safety_filter_unicode_evasion`) passed (1/1): **111/222**.
(`trend_load_ledger_separators`) failed (0/1): **111/223**.
(`hf_chat_history_cap`) failed (0/1): **111/224**.
(`jepa_rerank_hit_aliasing`) failed (0/1): **111/225**.
(`transformer_generate_penalty`) failed (0/1): **111/226**.
(`jepa_rerank_lexical_weight`) failed (0/1): **111/227**.
(`format_router_refusal_precedence`) passed (1/1): **112/228**.
(`version_diff_split_blocks_separators`) failed (0/1): **112/229**.
(`hungry_run_hungry_string_topics`) passed (1/1): **113/230**.
(`experts_hash_newline_accept`) failed (0/1): **113/231**.
(`scoreboard_load_jsonl_separators`) passed (1/1): **114/232**.
(`verifier_generate_samples_guard`) failed (0/1): **114/233**.
(`chat_human_import_entry_validation`) passed (1/1): **115/234**.
(`copy_tool_parse_json_constants`) failed (0/1): **115/235**.
(`instruction_single_json_key_parse`) failed (0/1): **115/236**.
(`sandbox_run_tests_temp_home_cleanup`) failed (0/1): **115/237**.
(`evaluation_load_archive_unicode_split`) passed (1/1): **116/238**.
(`accepted_tools_load_tools_entries`) failed (0/1): **116/239**.
(`safety_benign_kill_phrase_bypass`) failed (0/1): **116/240**.
(`adapter_load_examples_unicode_split`) passed (1/1): **117/241**.
(`audit_main_invalid_aisc_path_exit`) failed (0/1): **117/242**.
(`teacher_event_status_count_validation`) failed (0/1): **117/243**.
(`lora_merge_rank_integer_validation`) failed (0/1): **117/244**.
(`drift_huge_int_metric_overflow`) failed (0/1): **117/245**.
(`cava_cancel_permit_memory_query_precedence`) failed (0/1): **117/246**.
(`aisc_spec_main_error_exit_overflow`) passed (1/1): **118/247**.
(`self_improve_curriculum_result_encoding`) failed (0/1): **118/248**.
(`chat_server_resolve_adapter_metadata`) passed (1/1): **119/249**.
(`knowledge_graph_clamp_nonfinite_bounds`) passed (1/1): **120/250**.
(`agent_runtime_tag_audit_unicode_digits`) failed (0/1): **120/251**.
(`chat_server_improvement_ledger_unicode_split`) failed (0/1): **120/252**.
(`lora_normalize_adapter_weights_count_validation`) passed (1/1): **121/253**.
(`improvement_format_timestamp_utc_overflow`) passed (1/1): **121/254**.
(`chat_server_do_post_query_route`) failed (0/1): **121/255**.
(`lora_adapter_int_nonfinite_overflow`) passed (1/1): **122/256**.
The endpoint was reclaimed twice; cleanup ran afterwards
(VPS `NO_TUNNEL_PORT`, zero `colab-tunnel-v73` keys, local forward closed).
RESULT docs: `docs/RESULT_CAVA_AGENT_SELFMAINT_V132..V150.md`.
(`reliability_format_timestamp_utc_overflow`) passed (1/1): **123/257**.
(`doc_memory_integrity_transaction_lock`) failed (0/1): **123/258**.
(`agent_runtime_preview_delete_task_malformed`) failed (0/1): **123/259**.
(`agent_runtime_preview_prune_reports_cap`) failed (0/1): **123/260**.
(`answerability_extract_features_nonfinite_scores`) failed (0/1, endpoint 502/530): **123/261**.
(`research_queue_load_non_utf8_queue`) passed (1/1): **124/262**.
(`citation_gate_init_explicit_calibration_overflow`) passed (1/1): **125/263**.
(`chat_human_parse_due_huge_days_overflow`) failed (0/1): **125/264**.
(`chat_human_add_task_duplicate_id`) failed (0/1): **125/265**.
(`web_research_index_url_content_type_case`) passed (1/1): **126/266**.
(`escalation_unit_number_huge_int_overflow`) passed (1/1): **127/267**.
(`weekly_reports_init_max_entries_overflow`) passed (1/1): **128/268**.
(`feedback_stats_status_total_collision`) passed (1/1): **129/269**.
(`format_router_one_sentence_abbreviation`) failed (0/1): **129/270**.
(`adapter_candidates_metric_pair_object_validation`) passed (1/1): **130/271**.
(`teacher_verification_min_support_overflow`) passed (1/1): **131/272**.
(`numeric_router_large_amount_overflow`) failed (0/1): **131/273**.
(`version_diff_non_utf8_input`) passed (1/1): **132/274**.
(`accepted_tools_compile_version_validation`) failed (0/1): **132/275**.
(`chat_server_adapters_active_json_validation`) failed (0/1): **132/276**.
(`citation_gate_env_calibration_overflow`) passed (1/1): **133/277**.
(`agent_bridge_windows_path_segment_validation`) passed (1/1): **134/278**.
(`skills_from_dir_non_utf8_skill_error`) passed (1/1): **135/279**.
(`copy_tool_malformed_quoted_value`) passed (1/1): **136/280**.
(`jobs_spec_input_hash_trailing_newline`) passed (1/1): **137/281**.
(`format_router_arith_operand_boundaries`) failed (0/1): **137/282**.
(`doctor_check_port_invalid_port`) passed (1/1): **138/283**.
(`skill_tools_parse_huge_numeric_operand`) failed (0/1): **138/284**.
(`escalation_format_timestamp_utc_overflow`) passed (1/1): **139/285**.
(`aisc_spec_validated_evidence_huge_int`) failed (0/1): **139/286**.
(`instruction_check_word_forms_sibilant_plural`) passed (1/1): **140/287**.
(`recall_router_single_message_mapping`) passed (1/1): **141/288**.
(`adapter_candidates_build_candidate_numeric_overflow`) passed (1/1): **142/289**.
(`chat_human_format_skill_count_boundary`) passed (1/1): **143/290**.
(`calibrate_as_score_numeric_overflow`) passed (1/1): **144/291**.
(`answerability_gate_threshold_nonfinite`) passed (1/1): **145/292**.
(`teacher_provider_malformed_url`) failed (0/1): **145/293**.
(`citation_gate_threshold_overflow`) passed (1/1): **146/294**.
(`knowledge_gaps_stats_status_total_collision`) failed (0/1): **146/295**.
(`briefing_set_task_priority_id_overflow`) passed (1/1): **147/296**.
(`web_research_non_public_ip_blocking`) passed (1/1): **148/297**.
(`tool_registry_from_dir_decode_error`) passed (1/1): **149/298**.
(`ml_safety_moderation_threshold_validation`) failed (0/1): **149/299**.
(`safety_negated_benign_contractions`) failed (0/1): **149/300**.
(`memory_ledger_non_mapping_content_bypass`) passed (1/1): **150/301**.
(`evaluation_check_target_escape`) failed (0/1): **150/302**.
(`proactive_parse_datetime_offset_overflow`) passed (1/1): **151/303**.
(`copy_router_negated_format_phrase`) failed (0/1): **151/304**.
(`instruction_repair_exact_words_double_quotes`) failed (0/1): **151/305**.
(`jobs_jobreceipt_validate_digest_newline`) passed (1/1): **152/306**.
(`research_queue_stats_total_status_collision`) failed (0/1): **152/307**.
(`instruction_verifier_starts_with_multiple_quotes`) failed (0/1): **152/308**.
(`tool_planner_extract_json_nested_plan_bypass`) failed (0/1): **152/309**.
(`web_research_html_to_text_svg_title_leak`) passed (1/1): **153/310**.
(`skills_chain_recipe_non_utf8_decode_error`) passed (1/1): **154/311**.
(`contradictions_leading_zero_decimal_grouping`) failed (0/1): **154/312**.
(`agent_runner_windows_path_alias_validation`) failed (0/1): **154/313**.
(`scoreboard_record_run_timestamp_normalization`) passed (1/1): **155/314**.
(`memory_extractor_prose_bracket_json_array`) failed (0/1): **155/315**.
(`consensus_turkish_dotted_i_overlap`) failed (0/1): **155/316**.
(`expert_router_marker_word_boundaries`) failed (0/1): **155/317**.
(`knowledge_graph_extract_entities_turkish_dedup`) failed (0/1): **155/318**.
(`doc_ingest_html_inline_tag_spacing`) failed (0/1): **155/319**.
(`citation_gate_probability_huge_int_overflow`) passed (1/1): **156/320**.
(`chat_human_looks_like_question_word_boundary`) failed (0/1): **156/321**.
(`web_research_html_to_text_eof_flush`) passed (1/1): **157/322**.
(`chat_human_list_task_priority_word_order`) failed (0/1): **157/323**.
(`numeric_router_pure_hour_durations`) failed (0/1): **157/324**.
(`briefing_task_overdue_null_status`) passed (1/1): **158/325**.
(`knowledge_graph_entity_in_chunk_case`) passed (1/1): **159/326**.
(`copy_tool_normalize_pairs_none_key_value`) passed (1/1): **160/327**.
(`relations_abbreviation_end_single_letter_initial`) failed (0/1): **160/328**.
(`doc_ingest_html_starttag_skip_guard`) passed (1/1): **161/329**.
(`identity_router_capability_help_me_with`) passed (1/1): **162/330**.
(`claims_link_evidence_non_string_chunk`) passed (1/1): **163/331**.
(`hard_harm_multi_match_awareness_shield`) passed (1/1): **164/332**.
(`chat_benign_body_part_burning_fire`) passed (1/1): **165/333**.
(`answerability_prevalence_huge_int_overflow`) failed (0/1): **165/334**.
(`citation_gate_filter_huge_int_score_overflow`) passed (1/1): **166/335**.
(`accepted_tools_provenance_type_validation`) failed (0/1): **166/336**.
(`skills_max_chunks_strict_integer`) passed (1/1): **167/337**.
(`self_improve_invalid_ledger_rewrite`) failed (0/1): **167/338**.
(`quickstart_malformed_hf_spec`) failed (0/1): **167/339**.
(`jepa_fit_linear_map_ridge_validation`) failed (0/1): **167/340**.
(`growth_report_load_json_invalid_utf8`) passed (1/1): **168/341**.
(`jepa_rerank_override_lexical_weight_validation`) failed (0/1): **168/342**.
(`reliability_support_ratio_huge_int_overflow`) passed (1/1): **169/343**.
(`teacher_verification_reason_code_unhashable`) passed (1/1): **170/344**.
(`teacher_notes_source_url_malformed_authority`) failed (0/1): **170/345**.
(`jobs_receipt_output_hash_trailing_newline`) failed (0/1): **170/346**.
(`sandbox_run_command_infinite_timeout_overflow`) passed (1/1): **171/347**.
(`tool_planner_execute_plan_infinite_task_values_overflow`) passed (1/1): **172/348**.
(`feedback_next_id_malformed_stored_id_value_error`) failed (0/1): **172/349**.
(`briefing_sort_tasks_infinite_id_overflow`) passed (1/1): **173/350**.
(`knowledge_gaps_add_infinite_count_overflow`) passed (1/1): **174/351**.
(`research_queue_run_approved_infinite_limit_overflow`) passed (1/1): **175/352**.
(`experts_json_safe_huge_int_serialization`) failed (0/1): **175/353**.
(`weekly_reports_compare_nonfinite_metric_overflow`) failed (0/1): **175/354**.
(`hungry_teacher_questions_nonfinite_count_overflow`) passed (1/1): **176/355**.
(`aisc_coverage_report_nonfinite_calibration_overflow`) failed (0/1): **176/356**.
(`neural_reranker_init_nonfinite_bound_overflow`) failed (0/1): **176/357**.
(`timeline_extract_timeline_nonfinite_limit_overflow`) passed (1/1): **177/358**.
(`curiosity_propose_from_gaps_nonfinite_integer_args_overflow`) failed (0/1): **177/359**.
(`hf_backend_normalize_messages_pair_none_content_literal`) failed (0/1): **177/360**.
(`self_code_ast_code_findings_bare_except_missed`) failed (0/1): **177/361**.
(`format_router_arith_multiple_expressions_first_match`) passed (1/1): **178/362**.
(`calibrate_threshold_report_bool_threshold_coercion`) passed (1/1): **179/363**.
(`evaluation_verify_archive_gate_id_non_hex`) failed (0/1): **179/364**.
(`instruction_check_number_only_negative_integer_rejected`) passed (1/1): **180/365**.
(`knowledge_graph_build_graph_turkish_dotted_i_identity`) failed (0/1): **180/366**.
(`escalation_summarize_growth_lowercase_z_timestamp`) passed (1/1): **181/367**.
(`briefing_task_due_label_null_status_overdue`) passed (1/1): **182/368**.
(`doc_memory_stats_distinct_source_count`) passed (1/1): **183/369**.
(`weekly_reports_verify_missing_sha256_bypass`) failed (0/1): **183/370**.
(`consensus_compatible_numeric_equivalence`) failed (0/1): **183/371**.
(`relations_extract_relations_turkish_fold_dedup_sort`) failed (0/1): **183/372**.
(`audit_run_audit_overflow_error_escape`) failed (0/1): **183/373**.
(`knowledge_graph_graph_path_turkish_dotted_i_identity`) failed (0/1): **183/374**.
(`instruction_verifier_word_limits_nearest_cue`) failed (0/1): **183/375**.
(`briefing_task_list_label_null_status_overdue`) passed (1/1): **184/376**.
(`weekly_reports_repair_nonfinite_size_overflow`) failed (0/1): **184/377**.
(`research_queue_page_row_nonfinite_chunks`) failed (0/1): **184/378**.
(`weekly_reports_next_id_oversized_stored_id`) failed (0/1): **184/379**.
(`knowledge_gaps_next_id_oversized_stored_id`) failed (0/1): **184/380**.
(`experts_registry_get_oversized_int_json`) failed (0/1): **184/381**.
(`briefing_tag_audit_event_line_non_list_task_ids`) passed (1/1): **185/382**.
(`priority_tags_json_value_error_fallback`) failed (0/1): **185/383**.
(`scoreboard_validate_nonstring_entry_keys`) failed (0/1): **185/384**.
(`research_queue_next_id_oversized_stored_id`) passed (1/1): **186/385**.
(`doc_memory_extractive_summary_nonfinite_max_sentences`) passed (1/1): **187/386**.
(`copy_tool_main_text_file_unicode_error`) failed (0/1): **187/387**.
(`freshness_main_oversized_int_json`) failed (0/1): **187/388**.
(`knowledge_gaps_load_oversized_int_json`) passed (1/1): **188/389**.
(`doc_memory_sync_directory_dot_empty_prefix`) passed (1/1): **189/390**.
(`conversation_memory_apply_classifier_malformed_return`) failed (0/1): **189/391**.
(`claims_comparison_features_turkish_entity_fold`) failed (0/1): **189/392**.
(`tool_planner_text_del_control_char`) passed (1/1): **190/393**.
(`jobs_verify_receipt_undeclared_outputs`) passed (1/1): **191/394**.
(`answerability_years_drops_pre1900`) failed (0/1): **191/395**.
(`jepa_sadl_supply_nan_demand_zero`) failed (0/1): **191/396**.
(`instruction_repair_sentence_count_decimal_url`) failed (0/1): **191/397**.
(`chat_human_retrieve_nonpositive_k`) passed (1/1): **192/398**.
(`lora_parameters_non_lora_trainable`) failed (0/1): **192/399**.
(`defect_scan_group_reads_multiarg`) failed (0/1): **192/400**.
(`audit_summarize_results_error_ok`) passed (1/1): **193/401**.
(`neural_reranker_rerank_negative_k`) failed (0/1): **193/402**.
(`answerability_numbers_multi_separator`) failed (0/1): **193/403**.
(`instruction_verifier_one_sentence_numeric`) failed (0/1): **193/404**.
(`jepa_sigreg_directions_shape_validation`) failed (0/1): **193/405**.
(`instruction_verifier_select_answer_default_unknown_patterns`) failed (0/1): **193/406**.
(`lora_state_dict_root_lora_linear`) failed (0/1): **193/407**.
(`self_code_audit_tree_max_per_kind_type`) failed (0/1): **193/408**.
(`briefing_plan_goal_nonfinite_max_steps`) failed (0/1): **193/409**.
(`briefing_load_session_deep_json_recursion`) failed (0/1): **193/410**.
(`instruction_repair_int_value_overflow`) passed (1/1): **194/410**.
(`memory_extractor_init_max_items_validation`) failed (0/1): **194/411**.
(`weekly_reports_verify_nonfinite_size_overflow`) passed (1/1): **195/412**.
(`briefing_undo_delete_task_tag_nonfinite_id_overflow`) failed (0/1): **195/413**.
(`scoreboard_parse_benchmark_summary_deep_json_recursion`) passed (1/1): **196/413**.
(`improvement_gate_fields_method_type_validation`) failed (0/1): **196/414**.
(`skills_render_skill_negative_max_chars`) passed (1/1): **197/414**.
(`answerability_probability_nonfinite_feature`) passed (1/1): **198/415**.
(`defect_scan_scan_paths_bom_encoding`) failed (0/1): **198/416**.
(`escalation_read_json_deep_json_recursion`) failed (0/1): **198/417**.
(`cava_agent_memory_answer_non_string_text`) passed (1/1): **199/418**.
(`briefing_due_soon_tasks_nonfinite_days_overflow`) passed (1/1): **200/419**.
(`claims_hit_context_none_metadata_coercion`) passed (1/1): **201/420**.
(`reliability_load_jsonl_deep_json_recursion`) passed (1/1): **202/421**.
(`weekly_reports_matches_turkish_dotted_i`) failed (0/1): **202/422**.
(`instruction_repair_json_repairs_deep_json_recursion`) failed (0/1): **202/423**.
(`claims_claim_text_none_metadata_coercion`) passed (1/1): **203/424**.
(`scoreboard_pytest_counts_oversized_digit_token`) passed (1/1): **204/425**.
(`self_code_diff_load_deep_json_recursion`) failed (0/1): **204/426**.
(`instruction_verifier_number_oversized_digit_token`) passed (1/1): **205/427**.
(`adapter_candidates_number_huge_metric_overflow`) failed (0/1): **205/428**.
(`self_improve_curriculum_command_unmatched_quote`) failed (0/1): **205/429**.
(`answerability_load_profile_deep_json_recursion`) passed (1/1): **206/430**.
(`doc_memory_source_evidence_nonfinite_limit_page_overflow`) passed (1/1): **207/431**.
(`experts_list_deep_json_manifest_recursion`) failed (0/1): **207/432**.
(`tool_planner_propose_plan_deep_provider_json_recursion`) passed (1/1): **208/433**.
(`doc_memory_char_ngrams_none_text_coercion`) passed (1/1): **209/434**.
(`teacher_verification_payload_nonstring_keys`) passed (1/1): **210/435**.
(`briefing_task_tags_none_metadata_coercion`) passed (1/1): **211/436**.
(`agent_runtime_list_weekly_reports_nonfinite_limit_overflow`) passed (1/1): **212/437**.
(`drift_load_profile_deep_json_recursion`) failed (0/1): **212/438**.
(`adapter_candidates_exact_match_rate_huge_int_overflow`) failed (0/1): **212/439**.
(`doc_memory_chunks_nonfinite_limit_overflow`) failed (0/1): **212/440**.
(`improvement_read_json_deep_json_recursion`) failed (0/1): **212/441**.
(`numeric_router_money_huge_amount_digit_limit`) failed (0/1): **212/442**.
(`doc_memory_import_jsonl_falsy_source_coercion`) passed (1/1): **213/443**.
(`aisc_spec_collect_evidence_bom_deep_json_recursion`) passed (1/1): **214/444**.
(`curiosity_items_nonfinite_limit_overflow`) passed (1/1): **215/445**.
(`claims_normalized_turkish_dotted_i_fold`) failed (0/1): **215/446**.
(`agent_bridge_load_plan_deep_json_recursion`) failed (0/1): **215/447**.
(`agent_runner_load_packet_deep_json_recursion`) passed (1/1): **216/448**.
(`adapter_candidates_load_json_deep_json_recursion`) passed (1/1): **217/449**.
(`chat_human_tokens_turkish_dotted_i_fold`) failed (0/1): **217/450**.
(`doc_ingest_html_handle_data_skip_title_leak`) passed (1/1): **218/451**.
(`answerability_score_entropy_large_finite_overflow`) failed (0/1): **218/452**.
(`ml_safety_moderation_embed_nonfinite_validation`) failed (0/1): **218/453**.
(`briefing_weekly_report_line_task_counts_mapping`) passed (1/1): **219/454**.
(`briefing_render_plan_context_types`) failed (0/1): **219/455**.
(`doc_memory_embed_text_invalid_dim`) failed (0/1): **219/456**.
(`instruction_verifier_parse_number_huge_digits`) passed (1/1): **220/457**.
(`numeric_router_turns_non_iterable`) passed (1/1): **221/458**.
(`safety_tokens_uppercase_ascii_i_semantic_bypass`) passed (1/1): **222/459**.
(`adapter_candidates_key_copy_rate_huge_int_overflow`) passed (1/1): **223/460**.
(`chat_human_task_label_malformed_tags`) failed (0/1): **223/461**.
(`version_diff_diff_blocks_input_types`) failed (0/1): **223/462**.
(`doc_memory_format_citation_invalid_page`) failed (0/1): **223/463**.
(`briefing_pending_gaps_malformed_store`) failed (0/1): **223/464**.
(`web_research_html_handle_data_skip_title_leak`) passed (1/1): **224/465**.
(`conversation_memory_tokens_turkish_dotted_i_nonstr`) failed (0/1): **224/466**.
(`temporal_assess_validity_inverted_window`) passed (1/1): **225/467**.
(`improvement_record_decision_invalid_existing_ledger`) passed (1/1): **226/468**.
(`self_improve_load_signals_deep_json_recursion`) passed (1/1): **227/469**.
(`doc_ingest_html_blocks_finish_unclosed_heading`) failed (0/1): **227/470**.
(`doc_memory_add_blocks_result_nonfinite_page_overflow`) passed (1/1): **228/471**.
(`briefing_render_weekly_markdown_task_counts_mapping`) passed (1/1): **229/472**.
(`improvement_payload_from_args_deep_json_stdin`) passed (1/1): **230/473**.
(`chat_human_normalize_tags_malformed_container`) failed (0/1): **230/474**.
(`curiosity_propose_from_gaps_nonfinite_count_overflow`) failed (0/1): **230/475**.
(`calibrate_recommend_threshold_nonfinite_bound_overflow`) passed (1/1): **231/476**.
(`plan_audit_load_session_plan_runs_deep_json_recursion`) passed (1/1): **232/477**.
(`relations_extract_relations_nonfinite_limit_overflow`) failed (0/1): **232/478**.
(`skill_tools_date_offset_boundary_overflow`) passed (1/1): **233/479**.
(`recall_router_facts_determiner_switch_override`) passed (1/1): **234/480**.
(`tool_registry_validate_entry_provenance_type`) failed (0/1): **234/481**.
(`teacher_provider_init_nonfinite_timeout_overflow`) passed (1/1): **235/482**.
(`routed_route_target_short_identity_prompts`) passed (1/1): **236/483**.
(`contradictions_compare_sources_nonfinite_max_claims`) failed (0/1): **236/484**.
(`weekly_reports_list_nonfinite_limit_overflow`) failed (0/1): **236/485**.
(`priority_age_days_extreme_timezone_overflow`) passed (1/1): **237/486**.
