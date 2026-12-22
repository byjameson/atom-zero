# Pre-registration: Cava Agent self-maintenance gate v306

Frozen 2026-12-22, before the v306 hidden test package is committed and before
any run. v1-v303 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-32 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2ccb7e8`.
- Selector: `--replace-region src/atomzero/skill_tools.py:parse_exact_skill:lines:182:186`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skill_tools_parse_huge_numeric_operand_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skill_tools.parse_exact_skill leaks ValueError on huge numeric operands

`parse_exact_skill` converts matched digit groups with `int(value)` before the `try/except SkillToolError` block, so a 5000-digit operand raises `ValueError: Exceeds the limit (4300 digits) for integer string conversion` instead of returning `None`.

`parse_exact_skill` must move the `int()` conversions inside the try and catch `(SkillToolError, ValueError, OverflowError)`, returning None for huge/malformed tokens while preserving valid arithmetic/date controls, out-of-range results and empty input behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
