# Pre-registration: Cava Agent self-maintenance gate v73

Frozen 2026-12-16, before the v73 hidden test package is committed and before any
run. v1-v70 tasks are not reused. This is a **single-region timestamp
normalization** gate on `src/atomzero/improvement.py` `summarize_ledger`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the read-only timestamp audit flagged by the timestamp
finder branch (`research/timestamp_finder.py`, benchmark 5/5 recall on known
fixes).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048`, strict region
  semantics, bounded repair round, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `find:if record["at"] > last_at:`.
- Hidden tests copied into `tests/test_cava_v73_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, up to two repair rounds.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### summarize_ledger picks the latest record with a lexical string comparison of record['at']

Repair `summarize_ledger` in `src/atomzero/improvement.py`.

Current defect: summarize_ledger picks the latest record with a lexical string comparison of record['at'], so offset timestamps like 10:00+02:00 wrongly outrank the later 09:00Z instant.

Required behavior:

- Compare record timestamps by UTC instant and report last_at in canonical UTC Z form using _format_timestamp semantics.
- Offset timestamps must not beat a later UTC instant; a later offset record is reported normalized in UTC Z form.
- Canonical Z records keep their existing last_at; replace only the record['at'] comparison block in summarize_ledger.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
