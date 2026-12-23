# Pre-registration: Cava Agent self-maintenance gate v363

Frozen 2026-12-23, before the v363 hidden test package is committed and before
any run. v1-v359 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-50 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `a7b987b9`.
- Selector: `--replace-region src/atomzero/growth_report.py:_load_json:lines:52:53`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_growth_report_load_json_invalid_utf8_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### growth_report._load_json invalid UTF-8 replacement

growth_report._load_json decodes invalid UTF-8 with replacement characters instead of raising ValueError, so CLI exits 1 without a proper input error.

Strictly decode UTF-8/UTF-8-SIG files and raise ValueError on malformed byte sequences; CLI input errors exit 2 with input error present; preserve valid JSON and missing-file behavior.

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
