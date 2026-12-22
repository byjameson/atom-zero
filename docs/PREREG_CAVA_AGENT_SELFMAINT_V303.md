# Pre-registration: Cava Agent self-maintenance gate v303

Frozen 2026-12-22, before the v303 hidden test package is committed and before
any run. v1-v300 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-31 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `804f59c6`.
- Selector: `--replace-region src/atomzero/jobs.py:JobSpec.validate:lines:104:105`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_jobs_spec_input_hash_trailing_newline_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jobs.JobSpec.validate accepts 64-hex input hashes with trailing newline

`JobSpec.validate` checks `HEX64_RE.match(value.lower())` where `HEX64_RE` uses `^...$`; Python's `$` matches before a final newline, so `"a"*64 + "\n"` and `"A"*64 + "\n"` are accepted and `verify_receipt` reports ok for a malformed spec.

`JobSpec.validate` must use `HEX64_RE.fullmatch(value.lower())` so only exactly 64 hex characters are accepted (case-insensitive as before), while preserving unsafe path/duplicate output rejection and valid spec behavior.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
