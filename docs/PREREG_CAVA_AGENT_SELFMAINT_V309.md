# Pre-registration: Cava Agent self-maintenance gate v309

Frozen 2026-12-22, before the v309 hidden test package is committed and before
any run. v1-v306 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-33 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `675035eb`.
- Selector: `--replace-region src/atomzero/instruction_check.py:_word_forms:lines:67:72`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_instruction_check_word_forms_sibilant_plural_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### instruction_check._word_forms misses regular -es sibilant plurals

`_word_forms` only adds `value + "s"` and `-y` -> `-ies` forms; singular sibilants never get their regular `-es` plural, so `check_reply` for `contains_all` requiring `class` rejects `The classes start soon.` (same for box/bus/match/dish/glass).

`_word_forms` must add `value + "es"` for words ending in `s/x/z/ch/sh` and guard the existing `+s` branch with `elif not value.endswith(("s", "x", "z", "ch", "sh"))` so sibilants do not also get a spurious -s form, preserving all existing forms.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server. Transport (frozen before run): local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model, prompt, MAX_NEW, timeout and decision bands are unchanged.
