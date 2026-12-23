# Pre-registration: Cava Agent self-maintenance gate v397

Frozen 2026-12-23, before the v397 hidden test package is committed and before
any run. v1-v395 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-59 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69fd98de`.
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_word_limits:lines:163:185`.
- Hidden tests (14 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_verifier_word_limits_nearest_cue_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier._word_limits nearest cue attribution

In `src/atomzero/instruction_verifier.py`, `_word_limits()` accepts a min cue or max cue anywhere in a wide +/-90-character window around an "N words" match and checks min before max. A distant "at least" cue therefore turns a nearby "at most 10 words" maximum into `min_words=10`, and prompts containing both limits lose the maximum or both bounds. The cue nearest to each "N words" phrase must decide its role.

Compute the nearest min/max cue distance to each `N words` match and let the closer cue decide, preserving the maximum-frame tail rule.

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
