# Pre-registration: Cava Agent self-maintenance gate v425

Frozen 2026-12-24, before the v425 hidden test package is committed and before
any run. v1-v423 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-66 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `471eec0e`.
- Selector: `--replace-region src/atomzero/answerability.py:_numbers:lines:86:86`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_answerability_numbers_multi_separator_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### answerability._numbers multi-separator numbers

In `src/atomzero/answerability.py`, `_numbers()` uses NUMBER_RE which accepts only one separator group, so `$1,250.50` and `1,234,567` are split into fragments and inflate number features. Multi-separator numbers must remain one token so `novel_number`/`answer_candidate_count` are correct; simple decimals, single commas, percents, hyphen codes, years, empty inputs and plain integers stay unchanged.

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
