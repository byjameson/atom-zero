# Result: Cava Agent Memory Gate V1 (integrated arm)

Date: 2026-12-24. Branch: `research/cava-agent-memory-v1` (local-only; no push).
Base commit: `df433097fcac91895e2bdc8c181e9668c0052c73`.
Frozen prereg + baseline commit: `61ffd450a7d45dc36db1660463b73dcdc3141684`.
Implementation commit: `3c723b801194be9f548c3baa9a26a936e05b244c`.
Result JSON: `research/results/agent_memory_v1_integrated.json`
(LF-normalized SHA-256 `b812b4b9b548396642693d78e40ac0461eb4c46b5abfcda4c38da416aa5a9b6c`).

## Gate decision: PASS

Frozen gate `cava-agent-memory-v1` evaluated against the frozen baseline
`research/results/agent_memory_v1_baseline.json`
(SHA-256 `af29b3f60b65f1c7cff4fca168587586b23037727b1a4287034344f8e5cea54a`):

- `correctness_failures`: `[]`
- `efficiency_failures`: `[]`
- All scenarios A/B/C/D passed every frozen correctness check and both
  Scenario A efficiency thresholds and the Scenario D overhead cap.

No thresholds, checks, fixtures, manifest, eval script, baseline JSON or
prereg document were modified. This is a narrow synthetic, CPU-only,
no-LLM/no-network/no-Node result; it is not a release or general capability
claim.

## Implemented opt-in contract

- `ConversationMemory(path, ..., memory_engine: bool = False)`; default
  `False` preserves the prior schema, context outputs and behavior.
- With `memory_engine=True`: additive `archive_entries` table in the same
  SQLite DB (content hash, ref, session, ordinal, kind, label, line count,
  chars, exact text), migration/backfill of pre-existing events, lossless
  archiving of turns/tool observations, deterministic content-hash refs,
  bounded line-slice archive retrieval, compiled context with archive notes
  and query-relevant snippets, giant tool-fact isolation, and deterministic
  bounded `compact()`.
- `CavaAgent.retrieve_archive(query, *, session_id="default", max_chars=600)`
  and `CavaAgent.compact(session_id="default", *, max_chars=1200)` delegate to
  memory; `context()` / `wire_session_context()` propagate engine behavior.

## Exact integrated metrics / checks

Command:
`python research/agent_memory_eval.py --arm integrated --baseline research/results/agent_memory_v1_baseline.json --output research/results/agent_memory_v1_integrated.json`
(preceded by `--verify-only`: `manifest fixtures verified`).

### Scenario A: `long_tool_output`

- Checks: `all_recovery_effective=true`, `required_recovery_pass_count_met=true`,
  `archive_retrieval_bounded=true`, `retrieval_errors_none=true`.
- Recovery: `3/3` (direct context `3/3`, session prompt `3/3`, archive
  retrieval `3/3`; baseline was `1/3`).
- Sums: direct context `1448 chars / 362 tokens`; session prompt
  `1724 chars / 433 tokens`; retrieval `975 chars / 245 tokens`;
  effective context `2423 chars / 607 tokens`; effective prompt
  `2699 chars / 676 tokens`.
- Efficiency vs baseline direct (`2940 tokens`): effective context ratio
  `0.2064625850340136` (threshold `<= 0.60`), reduction `0.793537`.
- Efficiency vs flat reference (`94739 tokens`): effective prompt ratio
  `0.007135393027158826` (threshold `<= 0.50`), reduction `0.992865`.

### Scenario B: `compaction_reconstruction`

- All checks `true`: `compaction_available`, `compaction_result_valid`,
  `facts_preserved`, `recent_user_request_preserved`,
  `archive_pointer_present`, `archive_retrieval_available`, `bounded_chars`,
  `bounded_tokens`, `retrieval_bounded`, `retrieval_errors_none`,
  `deterministic_repeat`, `deterministic_reopen`.
- Compacted context: `742 chars / 186 tokens` (budget `1200 chars / 300
  tokens`); required facts `7/7`; archive refs `3`
  (`archive_pointer_present=true`, `archive_ref_count=3`).
- Plain engine context: `776 chars / 194 tokens`, `plain_context_truncated=false`;
  archive marker in plain context `false`, in retrieval `true`
  (`retrieval_chars=311`, `retrieval_tokens=78`, `retrieval_error=null`).
- Full transcript `126467 chars / 31617 tokens`, overflow `125267 chars`,
  `turns_over_budget=3`; `compaction_error=null`.

### Scenario C: `cross_session_recall`

- All checks `true`: `typed_constraint_recalled`, `typed_decision_recalled`,
  `typed_fact_recalled`, `typed_recall_all`, `archive_marker_recalled`,
  `archive_retrieval_bounded`, `retrieval_errors_none`.
- Typed query contexts: constraint `340 chars / 85 tokens`, decision
  `529 chars / 133 tokens`, fact `522 chars / 131 tokens` (all expected values
  present).
- Archive query context `529 chars / 133 tokens`; retrieval `170 chars / 43
  tokens`; `raw_tool_event_persisted=true`; marker in context `true`, in
  retrieval `true`, in plain search `false`; `search_result_count=4`.

### Scenario D: `short_control`

- Checks: `constraint_extracted=true`, `constraint_in_context=true`,
  `constraint_in_session_prompt=true`.
- Direct context `64 chars / 16 tokens` (baseline `16`, delta `0`, allowed
  `8`); session prompt `120 chars / 30 tokens` (baseline `30`, delta `0`,
  allowed `8`); active constraint records `1`.

## Verification

- `python -m py_compile src/atomzero/conversation_memory.py
  src/atomzero/cava_agent.py tests/test_agent_memory_archive.py
  tests/test_agent_memory_eval_v1_contracts.py`: OK.
- `python -m pytest -q tests/test_agent_memory_eval_v1_contracts.py
  tests/test_agent_memory_archive.py tests/test_cava_agent.py
  tests/test_conversation_memory.py
  tests/test_cava_agent_memory_answer_non_string_text.py
  tests/test_cava_agent_cancel_precedence.py
  tests/test_conversation_memory_apply_classifier_malformed_return.py
  tests/test_conversation_memory_tokens_turkish_dotted_i_nonstr.py`:
  **121 passed** (105 existing CavaAgent/ConversationMemory tests, 8 frozen
  eval-contract tests, 8 new archive/compaction tests).
- Frozen eval artifacts verified LF-normalized unchanged:
  `research/agent_memory_eval.py` `dd43305f4e55eb391cbde9291ba7e76e3abbeb199a34906f6ef319bbef539a42`;
  manifest `af7764fcc2b1ef090293aa05bd7c453ebcd3ddb3f0555a752b929e3d166cc4cc`;
  fixtures `514b2e45...0362`, `ad8393cc...6bc2`, `13fd4242...aa4f`,
  `2909b9ee...07bd`; baseline `af29b3f6...a54a`; prereg doc unchanged from
  freeze commit `61ffd450`.
- One necessary post-integration test edit:
  `tests/test_agent_memory_eval_v1_contracts.py` (LF-normalized SHA-256
  `823b58f785b8d6b7ce75b26d96a3591f34970e3417692d2ea5cf08912c93b8f6`,
  previously pinned at freeze as `8f611f03...e1b`) changed only the obsolete
  pre-integration test that asserted the integration contract was unavailable
  and that `--arm integrated` must return the missing-contract NO-GO. It now
  asserts the opt-in contract is available. No eval logic, threshold, check,
  fixture or frozen data file was changed.

## Limitations / notes

- The result applies only to the frozen synthetic scenarios on the static
  fixtures above; no LLM, network, Node runtime or real product wiring was
  used or evaluated.
- Archive retrieval is deterministic SQL fetch + in-process lexical line
  scoring (bounded excerpt), not a separate line-level FTS/vector index.
- Compiled context/compact archive notes cover archived `tool` entries;
  other archived messages are persisted and retrievable via
  `retrieve_archive` but are not surfaced as archive notes.
- Migration archives pre-existing `events` rows when the engine is first
  enabled on an existing DB; no encryption/retention changes were added.
- Contract test file differs from its freeze-commit pin only for the
  obsolete pre-integration assertion described above.
