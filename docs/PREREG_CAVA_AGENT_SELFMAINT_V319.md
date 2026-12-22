# Pre-registration: Cava Agent self-maintenance gate v319

Frozen 2026-12-22, before the v319 hidden test package is committed and before
any run. v1-v318 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-37 candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `b2a4d34e`.
- Selector: `--replace-region src/atomzero/web_research.py:_check_public:lines:70:74`.
- Hidden tests copied into run worktree by `run_gate.py` as
  `tests/test_prepared_web_research_non_public_ip_blocking_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### web_research._check_public allows CGNAT and multicast addresses

`_check_public` checks only private/loopback/link-local/reserved flags, so CGNAT `100.64.0.0/10` and IPv4/IPv6 multicast (`224.0.0.0/4`, `ff00::/8`) are allowed when `allow_private=False`; `fetch_url`/`index_url` proceed to `urlopen` for those non-public destinations.

`_check_public` must reject an address when `not ip.is_global or ip.is_multicast` in addition to the existing checks, preserving public hosts, allow_private=True, scheme/host validation and DNS failure behavior.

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
