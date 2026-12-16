# Pre-registration: Cava Agent self-maintenance gate v89

Frozen 2026-12-16, before the v89 hidden test package is committed and before
any run. v1-v88 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/briefing.py` `task_tag_audit_view`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the timestamp audit branch and prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/briefing.py:task_tag_audit_view:find:stamp = (now.strftime("%Y-%m-%d %H:%M")`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### briefing.py `task_tag_audit_view` generated stamp normalizes aware `now`

`task_tag_audit_view` in `src/atomzero/briefing.py` formats its `stamp` with
`now.strftime("%Y-%m-%d %H:%M")` whenever `now` is a datetime. For a
timezone-aware datetime this prints the wall clock in the datetime's own
offset instead of converting the instant to host-local time, so equivalent
instants with different offsets produce different `generated` stamps.

Required behavior:

- In `task_tag_audit_view`, when `now` is an aware datetime, convert it with
  `astimezone()` before formatting the existing `%Y-%m-%d %H:%M` stamp.
- Keep naive datetimes, explicit string `now` values and the default
  `time.strftime` path unchanged.
- Replace only the `stamp = (...)` assignment statement in
  `task_tag_audit_view`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Risks

- Identical raw `stamp = (...)` statements occur in several briefing views;
  the region selector uses the preceding `events = list(reversed(filtered))[:limit]`
  context so only `task_tag_audit_view`'s stamp is targeted.
