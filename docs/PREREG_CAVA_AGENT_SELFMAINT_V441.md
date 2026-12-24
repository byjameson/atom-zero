# Pre-registration: Cava Agent self-maintenance gate v441

Frozen 2026-12-24, before the v441 hidden test package is committed and before
any run. v1-v439 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-70 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `617d09df`.
- Selector: `--replace-region src/atomzero/defect_scan.py:scan_paths:lines:165:166`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_defect_scan_scan_paths_bom_encoding_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### defect_scan.scan_paths UTF-8 BOM handling

In `src/atomzero/defect_scan.py`, `scan_paths()` reads Python files with `encoding='utf-8'` instead of `'utf-8-sig'`; a valid UTF-8 BOM leaves U+FEFF so `ast.parse` raises SyntaxError and the file is skipped instead of scanned for duplicate-key/regex findings. `scan_paths()` must decode BOM-prefixed UTF-8 sources and report their findings like plain files; non-BOM syntax errors, clean files and existing duplicate/regex findings and CLI exit codes stay unchanged.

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
