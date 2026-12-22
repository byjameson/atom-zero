# Pre-registration: Cava Agent self-maintenance gate v333

Frozen 2026-12-22, before the v333 hidden test package is committed and before
any run. v1-v330 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-41 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `8aec2d5c`.
- Selector: `--replace-region src/atomzero/skills.py:ChainRecipeRegistry.from_skills_dir:lines:381:385`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skills_chain_recipe_non_utf8_decode_error_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### ChainRecipeRegistry.from_skills_dir leaks UnicodeDecodeError on non-UTF-8 recipes

`from_skills_dir` catches only `(OSError, json.JSONDecodeError)` when reading recipe JSON with utf-8-sig, so a non-UTF-8 recipe (e.g. `b'\xff\xfe'`) leaks raw `UnicodeDecodeError` instead of `SkillError` naming the file.

`from_skills_dir` must add `UnicodeDecodeError` to the read/parse except tuple and wrap it in `SkillError(f"{path.name}: {exc}")`, preserving valid/malformed/duplicate/CLI behavior.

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
