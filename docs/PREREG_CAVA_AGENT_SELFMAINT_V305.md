# Pre-registration: Cava Agent self-maintenance gate v305

Frozen 2026-12-22, before the v305 hidden test package is committed and before
any run. v1-v303 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-32 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `e2ccb7e8`.
- Selector: `--replace-region src/atomzero/doctor.py:check_port:lines:202:202`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_doctor_check_port_invalid_port_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct on Colab T4 via Cloudflare quick tunnel,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### doctor.check_port leaks OverflowError/TypeError on invalid ports

`check_port` catches only `OSError`; `sock.bind((host, port))` raises `OverflowError` for out-of-range ports (e.g. 70000/65536/-1/999999) and `TypeError` for non-integer ports (`"8013"`, None, 8013.5) instead of returning a fail `Check`.

`check_port` must validate that `port` is a non-bool integer in 0..65535 before `sock.bind` (raising OSError on violation) and catch `(OSError, OverflowError)`, returning the existing fail Check with 'not available' detail while preserving valid free ports and port 0.

## Decision bands
| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |

## Endpoint addendum (frozen 2026-12-22, before run)

Colab GPU quota returned a usage-limit block and Kaggle batch GPU sessions were not schedulable (plus Kaggle AUP excludes hosted LLM endpoints), so this gate is run on a rented Lium RTX 4090 pod using the identical `kaggle/cava_14b_server.py` Qwen2.5-Coder-14B-Instruct 4-bit nf4 server and a Cloudflare quick tunnel. Model, prompt, MAX_NEW, timeout and decision bands are unchanged.
- Transport note (frozen before run): the Cloudflare quick tunnel hostname did not resolve, so gates use a local SSH port-forward to the same Lium pod server (`http://127.0.0.1:18001/generate` -> pod `127.0.0.1:8000`); endpoint server, model and config unchanged.
