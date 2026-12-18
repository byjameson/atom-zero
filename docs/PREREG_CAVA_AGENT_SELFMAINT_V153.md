# Pre-registration: Cava Agent self-maintenance gate v153

Frozen 2026-12-18, before the v153 hidden test package is committed and
before any run. v1-v152 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/agent_bridge.py:main:find:if args.json:`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### Citation filtering crashes on non-JSON hit metadata

`CitationGate.filter` in `src/atomzero/citation_gate.py` clones each accepted
hit with `json.loads(json.dumps(hit))`. Hit metadata is arbitrary: documents
carry `Path` values, tuples, integer keys or bytes, and any one of them raises
`TypeError: Object of type WindowsPath is not JSON serializable`, failing the
whole answer path. The same round-trip also silently changes types (a tuple
becomes a list, the integer key `1` becomes `"1"`).

Replace the selected clone statement with a deep copy that preserves the
metadata types. The filtering decisions and the added
`citation_probability`/`citation_threshold` fields must stay unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
