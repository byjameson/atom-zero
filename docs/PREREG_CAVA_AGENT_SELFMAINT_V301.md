# Pre-registration: Cava Agent self-maintenance gate v301

Frozen 2026-12-22, before the v301 hidden test package is committed and before
any run. v1-v300 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-31 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `804f59c6`.
- Selector: `--replace-region src/atomzero/skills.py:SkillRegistry.from_dir:lines:118:122`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_skills_from_dir_non_utf8_skill_error_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### skills.SkillRegistry.from_dir leaks UnicodeDecodeError for non-UTF-8 skill JSON

`SkillRegistry.from_dir` reads each `*.json` with `encoding="utf-8-sig"` but catches only `(OSError, json.JSONDecodeError)`; non-UTF-8 bytes raise `UnicodeDecodeError` instead of `SkillError`, and CLI validate/list leak a traceback instead of exit 1 with a JSON error.

`SkillRegistry.from_dir` must add `UnicodeDecodeError` to the invalid-file except tuple and raise `SkillError(f"{path.name}: {exc}")`, preserving valid UTF-8/BOM skills, malformed JSON/invalid-field errors, missing-directory handling and CLI behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
