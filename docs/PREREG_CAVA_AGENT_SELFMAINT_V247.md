# Pre-registration: Cava Agent self-maintenance gate v247

Frozen 2026-12-21, before the v247 hidden test package is committed and
before any run. v1-v246 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e917ad8c` (the prereg commit that adds this
  package).
- Selector: `--replace-region
  src/atomzero/jepa_rerank.py:JEPAReranker.rerank:lines:131:134` (output copy/
  score assignment lines).
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_jepa_rerank_hit_aliasing_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jepa_rerank.rerank shallow-copies hits and aliases nested metadata

`JEPAReranker.rerank` uses `dict(hits[index])`, leaving nested dicts/lists
shared with caller input so mutating output metadata mutates caller hits.

`JEPAReranker.rerank` must return independent deep copies of hits so mutating
nested metadata/lists in returned hits cannot modify caller input, while
preserving ordering, tie order, scores, `k` and lexical blend.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
