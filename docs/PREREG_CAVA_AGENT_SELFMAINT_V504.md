# Pre-registration: Cava Agent self-maintenance gate v504

Frozen 2026-12-24, before the v504 hidden test package is committed and before
any run. v1-v503 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-86 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `63d09b1f`.
- Selector: `--replace-region src/atomzero/skill_tools.py:date_offset:lines:81:83`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skill_tools_date_offset_boundary_overflow_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skill_tools.date_offset boundary OverflowError

In `src/atomzero/skill_tools.py`, `date_offset()` adds the clamped day offset to `base` without guarding Python date-range overflow; dates near year 1/9999 raise raw OverflowError instead of SkillToolError and parse_exact_skill leaks it. date_offset must raise SkillToolError (never raw OverflowError) when base + timedelta(days=...) leaves Python's representable date range (max/min boundaries and huge day counts); parse_exact_skill returns None for such a prompt; valid boundary/regular offsets and other SkillToolError behavior stay unchanged.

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
