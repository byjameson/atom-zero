# Pre-registration: Cava Agent self-maintenance gate v253

Frozen 2026-12-21, before the v253 hidden test package is committed and
before any run. v1-v252 tasks are not reused. This is a single-region gate.
No model draft was used; the hidden tests are human-authored from the
prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `cd4bdc8e` (product HEAD before this package).
- Selector: `--replace-region src/atomzero/experts.py:ExpertManifest.validate:lines:82:85`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_experts_hash_newline_accept_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a Colab T4 endpoint through a
  Cloudflare quick tunnel, preflight `/health` + `/generate`,
  `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ExpertManifest.validate accepts hash with trailing newline

`HEX64_RE.match(value.lower())` accepts 64 hex chars followed by a newline
because `$` matches before trailing newline, letting tampered manifests verify.

`ExpertManifest.validate` must reject `base_sha256`/`adapter_sha256` values
with a trailing newline as not exactly 64 lowercase hex characters, while
preserving valid 64-hex acceptance (including safe lowercasing of uppercase
input), short/non-hex rejection, slug checks, digest and publish/verify
behavior.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
