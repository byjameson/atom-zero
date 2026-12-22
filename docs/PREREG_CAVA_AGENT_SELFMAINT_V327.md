# Pre-registration: Cava Agent self-maintenance gate v327

Frozen 2026-12-22, before the v327 hidden test package is committed and before
any run. v1-v324 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-39 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `cd485e93`.
- Selector: `--replace-region src/atomzero/instruction_repair.py:_exact_words_candidate:lines:153:160`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_repair_exact_words_double_quotes_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_repair._exact_words_candidate only scans single-quoted phrases

`repair_candidates('Return exactly 2 words: "warm bread"', parsed, ['wrong answer here'])` returns only the wrong answer; double-quoted phrases are not scanned (same with trailing punctuation, whitespace, apostrophes or wrong-length earlier phrase).

`_exact_words_candidate` must scan both double-quoted and single-quoted phrases, normalize whitespace, preserve apostrophes in double-quoted phrases, scan past wrong-length phrases and deduplicate, preserving existing behavior.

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
