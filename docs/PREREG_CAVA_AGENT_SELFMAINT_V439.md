# Pre-registration: Cava Agent self-maintenance gate v439

Frozen 2026-12-24, before the v439 hidden test package is committed and before
any run. v1-v435 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-69 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `5850a22d`.
- Selector: `--replace-region src/atomzero/skills.py:render_skill:lines:171:171`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skills_render_skill_negative_max_chars_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills.render_skill negative max_chars

In `src/atomzero/skills.py`, `render_skill()` ends with `prompt[:max_chars]`; negative `max_chars` uses Python negative slice semantics and returns the prompt with trailing characters removed instead of an empty string for a non-positive length cap. `render_skill()` must return an empty string when an integer `max_chars` is negative; zero, positive caps, None/default, long prompt truncation and placeholder/snippet rendering stay unchanged.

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
