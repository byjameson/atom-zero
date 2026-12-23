# Pre-registration: Cava Agent self-maintenance gate v350

Frozen 2026-12-23, before the v350 hidden test package is committed and before
any run. v1-v348 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-47 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e3520763`.
- Selector: `--replace-region src/atomzero/relations.py:_is_abbreviation_end:lines:73:79`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_relations_abbreviation_end_single_letter_initial_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### relations._is_abbreviation_end misses single-letter initials

relations._is_abbreviation_end returns False for single-letter initials like 'J.'/'A.'/'j.', so _sentences splits 'J. Smith went home.' and 'Dr. J. Smith went home.' after the initial.

_is_abbreviation_end must accept single-letter ASCII initials after known abbreviations as abbreviation ends, preserving 'Inc.', 'Dr.', 'U.S.', ordinary words and empty input behavior.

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
