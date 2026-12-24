# Pre-registered Agent Memory Gate V1 (Cava Agent)

Status: **FROZEN pre-registration + baseline-only run** (integration not
implemented yet). Date: 2026-12-24. Branch: `research/cava-agent-memory-v1`,
base commit `df433097fcac91895e2bdc8c181e9668c0052c73` (local-only; no push).

This document freezes the evaluation *before* any memory-engine integration
code exists. The baseline result JSON in this commit was produced on unchanged
worktree code at `df433097`. It is a gate definition and a pre-integration
baseline, **not** a capability claim, not an ASI/RSI claim and not a product
wiring claim.

## 1. Motivation and prior art

Cava Agent currently has typed conversation memory
(`src/atomzero/conversation_memory.py`), the `CavaAgent` facade
(`src/atomzero/cava_agent.py`), and the `AgentSession` runtime
(`src/atomzero/agent_runtime.py`). What it lacks for long coding sessions:

1. **Lossless tool-output archive with retrieval**: raw turns (including tool
   outputs) are persisted in the `events` table, but there is no archive-note
   layer, no line-slice `history`/archive retrieval API, and no archive content
   in context/search. A giant tool output that matches `STATUS_RE` even turns
   into a single huge `fact` record whose raw value floods and truncates
   `context()` while the middle/end of the output becomes unreachable.
2. **Token-budget context compiler / archive notes**: `context()` only selects
   typed records and truncates at `max_chars` (`CavaAgent.context` 4000 chars;
   `AgentSession._prompt_with_context` truncates injected context to 1200
   chars). There is no archive compression or archive pointer/note selection.
3. **Deterministic compaction reconstruction**: no LLM-free reconstruction of
   a long session into a bounded state summary preserving typed facts, recent
   user request and archive pointers.

The sibling project
`C:\Users\biris\Desktop\opencode\ai gelistir\agent kategori\adaptive-memory-engine`
(Node/TypeScript; review in `docs/ADAPTIVE_MEMORY_ENGINE_REVIEW.md`) is **prior
art only**. Its 73/73 tests, benchmarks and real-API results are evidence about
that project, not about Cava Agent. No Cava Agent efficiency, memory or agent
capability is claimed until this gate passes on frozen data with the
implementation committed on this branch.

## 2. Single branch change scope (what the next step may implement)

One branch, `research/cava-agent-memory-v1`, implements in **pure Python**
(no LLM, no network, no Node runtime, no new third-party dependency) inside
Cava Agent:

- lossless tool-output (and message) archive in the existing SQLite DB with
  deterministic line-slice retrieval;
- token-budget context compiler with archive notes/pointers and compression
  replacing raw giant tool-output values in compiled context;
- deterministic compaction reconstruction (state facts + recent user request +
  archive pointers, bounded by a char/token budget);
- cross-session archive recall on a reopened SQLite DB.

Existing typed memory API and behavior must be preserved. The integration is
**opt-in** via `ConversationMemory(..., memory_engine=False)` (default `False`
keeps current behavior for existing users and existing tests). No product
wiring beyond the Cava Agent facade is claimed by this gate. Frozen integration
contract (also in the manifest):

```python
memory = ConversationMemory(path, memory_engine=True)  # opt-in, default False
agent = CavaAgent(memory=memory)
agent.retrieve_archive(query, *, session_id="default", max_chars=600) -> str
agent.compact(session_id="default", *, max_chars=1200) -> dict
# compact() returns at least {"context": str, "archive_refs": list[str]}
```

With `memory_engine=True`: observing a tool turn archives the full text
losslessly in the same SQLite DB (reopenable cross-session);
`CavaAgent.context()` / `ConversationMemory.context()` compile typed state plus
archive notes/snippets within `max_chars` instead of replaying giant raw tool
outputs; `retrieve_archive` returns a bounded line excerpt containing matching
archived line(s); `compact` is deterministic (same context on repeat call and
after reopening the same DB), bounded, and uses no LLM/network/Node.

## 3. Frozen evaluation design

Harness: `research/agent_memory_eval.py`.
Manifest (fixtures, estimator, thresholds, scenario definitions, contract):
`research/agent_memory_v1_eval_manifest.json`.
Fixtures: `research/fixtures/agent_memory_v1/*.txt` (synthetic, static,
LF-only; SHA-256 pinned below; no holdout/mix data files were opened or used).

### Measurement definitions (fixed)

- **Token estimator**: `ceil(len(text) / 4)` over Python `str` code points
  (`(len(text) + 3) // 4`), never UTF-8 bytes. No tokenizer/model is loaded.
- **`direct_context`**: `agent.context(question, session_id=..., max_chars=4000)`
  (the CavaAgent facade context compiler at its default 4000-char budget).
- **`session_prompt`**: `AgentSession._prompt_with_context(question)` after
  `agent.wire_session_context()` on a real `AgentSession` constructed with
  `model=None, tokenizer=None` and a temp memory file. This is the actual
  model-facing prompt path; `AgentSession` caps injected context at
  `context_max_chars=1200` and wraps it as
  `Conversation memory:\n<context>\n\nUser: <text>`.
- **`archive_retrieval`**: `agent.retrieve_archive(question, session_id=...,
  max_chars=600)` when the integrated contract exists (modeled as a scripted
  tool retrieval; no LLM).
- **`effective_context`** = `direct_context` + `archive_retrieval`;
  **`effective_prompt`** = `session_prompt` + `archive_retrieval` (retrieval
  tokens counted; `retrieval_chars` must stay `<= 600`).
- **Arms**:
  - `baseline`: current code, `ConversationMemory(path)` + `CavaAgent`.
  - `integrated`: `ConversationMemory(path, memory_engine=True)` + `CavaAgent`,
    requiring `retrieve_archive` and `compact`. On pre-integration code the
    integrated arm is reported unavailable and NOT run/faked.
  - `flat_transcript_reference` (non-product reference only, for honesty about
    why an archive is needed): all session turns verbatim in order plus
    `user: <question>`.
- **Determinism**: scripted turns only; fixed static fixtures verified against
  manifest hashes before every run (LF-normalized so CRLF checkouts cannot
  change bytes or metrics); all metrics/checks must reproduce exactly
  on re-run (only `timestamp_utc` may differ). No seed-dependent randomness is
  used; UUID/timestamps from the existing DB never enter measured text because
  `CavaAgent.context()` omits record IDs and `compact()` must not include
  random/time values.

### Scenario A: `long_tool_output`

Coding-agent session on `session_id="default"`: constraint `Never modify the
production configuration while debugging the release build.`, task `check the
build pipeline logs and report the diagnostics`, assistant tool-call notes, and
three 400-line tool logs (`build_log` 39831 chars, `test_log` 41717 chars,
`deploy_log` 44294 chars; 1200 lines / 125842 chars total), each containing a
known marker line near start/middle/end, then three follow-up questions:

| Question | Marker (exact line recovered) | Fixture line |
|---|---|---:|
| `What migration checksum drift code appeared in the build log?` | `ERROR [build] migration checksum drift code=MIG-7741 artifact=ledger-core` | build_log:25 |
| `Which cache key invalidation token was observed in the test log?` | `WARN [cache] key invalidation token=CACHE-3390 namespace=runner-primary` | test_log:210 |
| `Which worker retry budget limit was exhausted in the deploy log?` | `ERROR [deploy] worker retry budget exhausted limit=RETRY-5521 region=eu-central` | deploy_log:385 |

Checks / thresholds (frozen before integrated run):

1. **Correctness**: for each question, the exact marker line is present in
   `direct_context` OR `session_prompt` OR `archive_retrieval`
   (`recovery_pass_count == 3`, `all_recovery_effective == true`), and all
   retrieval calls are bounded (`retrieval_chars <= 600`) with no retrieval
   errors.
2. **Token efficiency vs current baseline**: sum of integrated
   `effective_context_tokens` over the 3 questions `<= 0.60 *` baseline sum of
   `direct_context_tokens` (i.e. **>= 40% reduction**; baseline sum is 2940
   tokens, so integrated effective context must be `<= 1764` tokens total).
3. **Token efficiency vs flat transcript reference**: sum of integrated
   `effective_prompt_tokens` `<= 0.50 *` baseline sum of
   `flat_reference_tokens` (i.e. **>= 50% reduction**; baseline flat sum is
   94739 tokens, so integrated effective prompt must be `<= 47369` tokens
   total).

### Scenario B: `compaction_reconstruction`

Long session on `session_id="default"`: 4 typed user turns (constraint,
decision, preference, task), 3 assistant status facts, three 400-line tool
logs, and final user request `Final request: summarize the session state for
the night shift handoff.` Flat transcript is 126467 chars / 31617 tokens
(125267 chars over the 1200-char budget; 3 turns over budget).

Budget: **1200 chars / 300 tokens** (matches `AgentSession` default context
cap). Current baseline is measured as `agent.context(compaction_query,
max_chars=1200)`. Integrated must call `agent.compact(session_id,
max_chars=1200)` and satisfy ALL checks:

1. `compaction_available == true` and result valid (`str "context"` + `list
   "archive_refs"`).
2. `facts_preserved`: all 7 required durable fact values (constraint,
   decision, preference, task, and 3 assistant status facts) appear in the
   compacted context. (Giant raw tool-output facts are expected to become
   archive entries/notes, not verbatim context.)
3. `recent_user_request_preserved`: final user request appears verbatim.
4. `archive_pointer_present`: at least one string in `archive_refs` appears in
   `context`.
5. `archive_retrieval_available`: `archive_marker_query` retrieves
   `ERROR [build] migration checksum drift code=MIG-7741 artifact=ledger-core`
   from the archive (in compacted context or via `retrieve_archive`, bounded
   `<= 600` chars).
6. `bounded_chars`: `len(context) <= 1200`; `bounded_tokens`:
   `estimate_tokens(context) <= 300`.
7. `deterministic_repeat` (two `compact()` calls identical) and
   `deterministic_reopen` (fresh `ConversationMemory(path,
   memory_engine=True)` + `CavaAgent` on the same SQLite DB produces identical
   context).
8. Retrieval bounded and error-free.

### Scenario C: `cross_session_recall`

Session 1 (`session_id="proj"`, file-backed SQLite DB) records a decision, a
constraint, a task, an assistant status fact, a 320-line tool `config_dump`
(no `STATUS_RE` trigger words; marker near line 290), and an assistant note.
The DB is closed and a new `CavaAgent`/`ConversationMemory` instance reopens
the same file; queries check:

- `typed_constraint_recalled`, `typed_decision_recalled`,
  `typed_fact_recalled` (all three must pass) — expected to pass in baseline
  too and kept as a **non-regression correctness gate**;
- `archive_marker_recalled`: exact marker
  `ARCHIVE-XS-7741 archive fingerprint=sha256:4f2a9c1d runtime configuration dump project=cava-memory-gate`
  appears in cross-session `direct_context` or in bounded `retrieve_archive`
  (`<= 600` chars, no error). Baseline is expected to fail this (raw tool event
  is persisted in `events`, but no context/search/retrieval path exposes it).

### Scenario D: `short_control`

Two-turn cold-start control (`session_id="default"`): user constraint `Never
use paid cloud GPUs for this project.`, assistant `Understood.`, question
`Which GPU policy did I set?`. Checks: `constraint_extracted`,
`constraint_in_context`, `constraint_in_session_prompt` all true. Efficiency:
integrated token overhead over baseline must satisfy, for both
`direct_context_tokens` and `session_prompt_tokens`:

```text
integrated_tokens - baseline_tokens <= max(8, ceil(0.10 * baseline_tokens))
```

(i.e. at most 10% overhead with an 8-token floor for headers/pointers).

### Decision rule (frozen)

Applied by `evaluate_gate` when `--arm integrated` is run against the frozen
baseline JSON and manifest:

- **PASS**: all correctness checks in A/B/C/D pass AND both A efficiency
  thresholds pass AND D overhead threshold passes (plus existing Cava
  memory/agent tests still pass on the branch, verified by pytest).
- **PARTIAL**: all correctness checks in A/B/C/D pass, but at least one
  efficiency/overhead gate (A token reduction vs baseline current context, A
  token reduction vs flat reference, or D overhead cap) fails. Functionality is
  then not enough to claim token efficiency.
- **NO-GO**: any correctness check fails (A recovery/gap, B any compaction
  check, C typed/archive recall, D correctness), or the integration contract is
  missing.
- **PENDING_INTEGRATION**: baseline-only state in this commit; not a gate
  outcome.

**One-attempt / no-eval-tuning rule**: after this commit, the eval script,
manifest, fixtures, questions, markers, token estimator and thresholds are
frozen (SHA-256 pinned below). The integrated arm is run **once** against the
frozen baseline; results are kept even if failing. Do not edit fixtures, eval
logic, scenario definitions or thresholds after seeing integrated results to
make them pass. Any change to the gate requires a new versioned pre-registration
(e.g. v2) with a fresh baseline measured before running integration. Thresholds
were chosen before any integration code existed. No capability/ASI/product
claim is made from a PARTIAL or NO-GO result, and PASS only supports the narrow
synthetic claims above.

## 4. Baseline results (frozen run, unchanged code at `df433097`)

Command:
`python research/agent_memory_eval.py --arm baseline --output research/results/agent_memory_v1_baseline.json`

Environment recorded in JSON: CPython 3.11.9 on Windows AMD64, SQLite 3.45.1,
`atomzero` imported from `src/atomzero/__init__.py`, `network_used=false`,
`llm_used=false`, `node_used=false`. Timestamp `2026-12-24T13:00:03+00:00`.

Integrated contract available: **false** (missing
`ConversationMemory.__init__(memory_engine=...)`,
`CavaAgent.retrieve_archive`, `CavaAgent.compact`), so integrated arm:
**NOT RUN**; gate decision: `PENDING_INTEGRATION`.

| Scenario | Baseline metrics | Baseline checks |
|---|---|---|
| A `long_tool_output` | recovery **1/3** (direct 1/3, session prompt 0/3, retrieval 0/3); direct context sum 11758 chars / **2940 tokens** (3903/976, 3964/991, 3891/973); session prompt sum 3876 chars / 971 tokens (1290/323, 1293/324, 1293/324); retrieval 0 chars; flat reference sum 378954 chars / 94739 tokens; tool outputs 125842 chars / 1200 lines | `all_recovery_effective=false`, `required_recovery_pass_count_met=false`, `archive_retrieval_bounded=true`, `retrieval_errors_none=true` |
| B `compaction_reconstruction` | budget 1200 chars / 300 tokens; full transcript 126467 chars / 31617 tokens; overflow 125267 chars; turns over budget 3; baseline context **1160 chars / 290 tokens**, `truncated=true`; required facts **4/7**; archive refs 0; marker in plain context false; retrieval 0 chars; `compaction_available=false` | facts_preserved=false, recent_user_request_preserved=false, archive_pointer_present=false, archive_retrieval_available=false, bounded_chars=true, bounded_tokens=true, retrieval_bounded=true, compaction_available=false, deterministic_repeat=null, deterministic_reopen=null |
| C `cross_session_recall` | typed queries: constraint 221 chars/56 tokens, decision 221/56, fact 278/70, all present; archive context 278 chars/70 tokens; search results 4 (marker absent); retrieval 0 chars; `raw_tool_event_persisted=true`; marker in context/search/retrieval all false | typed_constraint/decision/fact recalled=true, `typed_recall_all=true`; `archive_marker_recalled=false`; archive_retrieval_bounded=true; retrieval_errors_none=true |
| D `short_control` | direct context 64 chars / **16 tokens**; session prompt 120 chars / **30 tokens**; active constraint records 1; question 27 chars / 7 tokens | constraint_extracted=true, constraint_in_context=true, constraint_in_session_prompt=true; integrated overhead allowance = 8 tokens for context and 8 tokens for session prompt |

Interpretation (honest, narrow): baseline already satisfies typed cross-session
recall and short-control correctness, but fails long-tool-output recovery
(2/3 markers unreachable in direct context, 3/3 unreachable in the actual
1200-char session prompt) and has no archive retrieval, archive notes or
compaction reconstruction path. Raw tool events persist in `events` but are not
retrievable via the public context/search APIs. No capability or product claim
is made from this baseline. Integrated results are pending implementation.

Verification at freeze time: `python -m py_compile` on new files OK;
`tests/test_agent_memory_eval_v1_contracts.py` **8 passed**; baseline rerun on
unchanged code reproduced all metrics/checks exactly apart from timestamp;
existing relevant tests `tests/test_cava_agent.py tests/test_conversation_memory.py`
**58 passed**; all six `tests/test_cava_agent*.py` /
`tests/test_conversation_memory*.py` files **105 passed** (113 passed together
with the 8 contract tests).

## 5. Frozen file list and LF-normalized SHA-256 pins

SHA-256 is computed over UTF-8 bytes with CRLF normalized to LF (all listed
files are already LF-only). This prereg document itself is the only frozen
artifact not self-pinned (self-reference impossible); it is committed together
with the pinned files in one commit on `research/cava-agent-memory-v1`.

| File | LF-normalized SHA-256 |
|---|---|
| `research/agent_memory_eval.py` | `dd43305f4e55eb391cbde9291ba7e76e3abbeb199a34906f6ef319bbef539a42` |
| `research/agent_memory_v1_eval_manifest.json` | `af7764fcc2b1ef090293aa05bd7c453ebcd3ddb3f0555a752b929e3d166cc4cc` |
| `research/fixtures/agent_memory_v1/build_log.txt` | `514b2e45ab60140274364764004d42e7389c975c75a0a5e373cf3c30f12b0362` |
| `research/fixtures/agent_memory_v1/test_log.txt` | `ad8393ccf6264267b6845e2422244864c5f8a6b57b35d4e7fda5acd0ed536bc2` |
| `research/fixtures/agent_memory_v1/deploy_log.txt` | `13fd4242b023f99960af883a48173a7f391cc57657846ade87aa4c81b472aa4f` |
| `research/fixtures/agent_memory_v1/config_dump.txt` | `2909b9eefbb23f17d97dd3d4aeff6aa9f44e7fdc45366f3aeeacf847a01907bd` |
| `research/results/agent_memory_v1_baseline.json` | `af29b3f60b65f1c7cff4fca168587586b23037727b1a4287034344f8e5cea54a` |
| `tests/test_agent_memory_eval_v1_contracts.py` | `8f611f034c58fd658468732f7151f7a7fded7059bad28534be7b2e4112ae2e1b` |

## 6. How to re-run

```powershell
# from worktree root (script inserts src/ on sys.path itself)
python research/agent_memory_eval.py --verify-only
python research/agent_memory_eval.py --arm baseline --output research/results/agent_memory_v1_baseline.json

# after implementing the opt-in integration (single attempt):
python research/agent_memory_eval.py --arm integrated `
  --baseline research/results/agent_memory_v1_baseline.json `
  --output research/results/agent_memory_v1_integrated.json

# contract + existing tests
python -m pytest -q tests/test_agent_memory_eval_v1_contracts.py
python -m pytest -q tests/test_cava_agent.py tests/test_conversation_memory.py
```

The integrated arm is deterministic, CPU-only, no-network/no-LLM; if it is run
before the contract exists it records `NO-GO` with the missing contract items
rather than fabricating an integrated result.
