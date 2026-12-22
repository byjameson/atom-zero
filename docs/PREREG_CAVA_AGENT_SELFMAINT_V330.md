# Pre-registration: Cava Agent self-maintenance gate v330

Frozen 2026-12-22, before the v330 hidden test package is committed and before
any run. v1-v327 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-40 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b753a06d`.
- Selector: `--replace-region src/atomzero/instruction_verifier.py:_parse_starts_with:lines:258:268`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_verifier_starts_with_multiple_quotes_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_verifier._parse_starts_with takes first quote instead of cue-attached word

`parse_check("Use the word 'hello' in a sentence. Start your reply with 'Sure'.")` returns `('starts_with', {'word': 'hello'})`; `select_answer` then accepts a candidate starting with Hello and rejects the requested Sure.

`_parse_starts_with` must select the quoted word attached to the opening-word cue (start/open/begin/first/front/opener/opens) rather than blindly taking the first quoted phrase, preserving existing cue/no-cue behavior.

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
