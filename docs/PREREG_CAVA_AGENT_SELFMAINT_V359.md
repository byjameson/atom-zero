# Pre-registration: Cava Agent self-maintenance gate v359

Frozen 2026-12-23, before the v359 hidden test package is committed and before
any run. v1-v355 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-49 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b9dc6cb2`.
- Selector: `--replace-region src/atomzero/skills.py:_validate_skill:lines:82:86`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skills_max_chunks_strict_integer_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills._validate_skill coerces or overflows max_chunks

_validate_skill accepts bool/float/string or oversized max_chunks values, coercing or leaking OverflowError instead of SkillError.

Require max_chunks to be a real JSON integer (bool excluded) clamped to 1..12; raise SkillError for invalid values without OverflowError, preserving valid clamped behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were
not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so gates use a
rented Lium RTX 4090 pod with the identical `kaggle/cava_14b_server.py`
Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport: local SSH port-forward
to the same pod server (`http://127.0.0.1:18001/generate` -> pod
`127.0.0.1:8000`); model/prompt/MAX_NEW/timeout/bands unchanged.
