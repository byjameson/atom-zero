# Pre-registration: Cava Agent self-maintenance gate v338

Frozen 2026-12-23, before the v338 hidden test package is committed and before
any run. v1-v336 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-43 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `fa48a818`.
- Selector: `--replace-region src/atomzero/consensus.py:_overlap:lines:53:57`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_consensus_turkish_dotted_i_overlap_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### consensus._overlap does not fold Turkish dotted capital I

Claims with Turkish dotted capital I versus lowercase i fail to overlap: audit_consensus reports cluster_count=2, consensus_clusters=0 and cluster_claims returns 2 clusters for equivalent claims.

consensus._overlap must use repository turkish_lower case folding for tokens (including U+0130), preserving all other consensus behavior.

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
