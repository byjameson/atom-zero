# Pre-registration: Cava Agent self-maintenance gate v107

Frozen 2026-12-16, before the v107 hidden test package is committed and
before any run. v1-v106 tasks are not reused. This is a **single-region
JSON object scan** gate on `src/atomzero/instruction_check.py` `check_reply`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate notes.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/instruction_check.py:check_reply:find:if kind == "json_keys":`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### instruction_check.py `check_reply` scans JSON objects

`check_reply` in `src/atomzero/instruction_check.py` validates `json_keys`
answers with `JSON_RE = re.compile(r"\{.*\}", re.S)`, a greedy pattern. A
reply such as `Draft {not json} then result: {"name": "Core A", "price": 12}`
makes the pattern span from the first `{` to the last `}`, so `json.loads`
fails and a valid object carrying every requested key is rejected as
`bad_json`. The same happens when one JSON object appears after another
object lacking required keys.

Required behavior:

- Replace the `if kind == "json_keys": ...` block in `check_reply` with a
  scan over every `{` position using `json.JSONDecoder().raw_decode`: skip
  values that are not objects, compare lowercased keys as before, accept the
  first object that contains all requested keys, and keep the `missing=...`
  note when no scanned object has them all.
- When no object can be decoded, keep the existing `no_json` / `bad_json`
  distinction.
- Replace only the `json_keys` block in `check_reply`.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
