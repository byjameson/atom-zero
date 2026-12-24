# Pre-registration: Cava Agent self-maintenance gate v447

Frozen 2026-12-24, before the v447 hidden test package is committed and before
any run. v1-v443 tasks are not reused. Single-region gate; hidden tests are
human-authored from the prepared audit-71 candidate. Selector regions contain
function-body statements only (no def/decorator lines).

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of `adfd662a`.
- Selector: `--replace-region src/atomzero/weekly_reports.py:WeeklyReportArchive._matches:lines:165:171`.
- Hidden tests (11 collected) copied into run worktree by `run_gate.py` as
  `tests/test_prepared_weekly_reports_matches_turkish_dotted_i_t1.py`.
- Model: Qwen2.5-Coder-14B-Instruct 4-bit nf4 server (`kaggle/cava_14b_server.py`),
  `ATOMZERO_MODEL_TIMEOUT=120`; endpoint transport per addendum below.
- Launched through `research/unattended_loop.py` in a bounded session.

## Task

### weekly_reports._matches Turkish dotted I

In `src/atomzero/weekly_reports.py`, `_matches()` uses plain `.lower()`, turning Turkish capital dotted I (U+0130) into 'i' plus a combining dot; ASCII query 'istanbul'/'Istanbul' misses dotted-I titles and dotted-I query misses ASCII titles in list/count. `_matches()` must fold haystack and needle with Turkish-aware lowercasing so dotted/ASCII I queries and fields (title/name/path) match consistently; ASCII queries, empty queries, tags and absent or None fields stay unchanged.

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
