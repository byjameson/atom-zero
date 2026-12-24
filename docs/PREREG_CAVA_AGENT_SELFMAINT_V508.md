# Pre-registration: Cava Agent self-maintenance gate v508

Frozen 2026-12-24, before the v508 hidden test package is committed and before
any run. v1-v507 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-87 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `69024a16`.
- Selector: `--replace-region src/atomzero/routed.py:route_target:lines:75:100`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_routed_route_target_short_identity_prompts_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### routed.route_target short identity prompts

In `src/atomzero/routed.py`, `route_target()` checks only substring terms from IDENTITY and never uses the existing `_short_identity()` helper/SHORT_IDENTITY table, so exact short identity prompts such as 'What can you help me with?' fall through to echo instead of identity. Exact short identity prompts normalized from the last user turn must route to identity (and to base in route_text when a base path exists); longer prompts with extra words, benign chat, factual and sensitive prompts must keep their existing routes.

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
