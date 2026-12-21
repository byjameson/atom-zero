# Pre-registration: Cava Agent self-maintenance gate v257

Frozen 2026-12-21, before the v257 hidden test package is committed and
before any run. v1-v255 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `34302722` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/copy_tool.py:parse_rendered:lines:421:424`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_copy_tool_parse_json_constants_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### copy_tool.parse_rendered accepts non-standard JSON constants

`parse_rendered` uses default `json.loads`, accepting `NaN`/`Infinity`/
`-Infinity` in JSON mode.

`parse_rendered` must reject these non-standard JSON constants with
ValueError, while preserving valid JSON object parsing, duplicate-key
rejection, non-object rejection, malformed-JSON errors and KV/YAML parsing.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
