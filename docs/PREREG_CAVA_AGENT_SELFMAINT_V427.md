# Pre-registration: Cava Agent self-maintenance gate v427

Frozen 2026-12-24, before the v427 hidden test package is committed and before
any run. v1-v423 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-66 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `471eec0e`.
- Selector: `--replace-region src/atomzero/jepa.py:sigreg:lines:249:254`.
- Hidden tests (12 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_jepa_sigreg_directions_shape_validation_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### jepa.sigreg directions shape validation

In `src/atomzero/jepa.py`, `sigreg()` indexes `directions.shape[1]` assuming 2-D: 1-D/0-D/3-D tensors and non-tensors leak IndexError/RuntimeError/AttributeError instead of ValueError, and one-row z returns before validating directions. Malformed directions (non-tensor, wrong rank, wrong width) must raise `ValueError('directions must be (M, dim)')` even for one-row z; valid 2-D directions, one-row valid/no-directions zero return, non-2D z rejection and deterministic scores stay unchanged.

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
