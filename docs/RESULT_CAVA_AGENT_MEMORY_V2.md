# Result: Cava Agent Memory V2 (integrated arm) — Archive Recall v2: FTS5 line index + message archive notes, opt-in

- Date (local): **2026-12-25** (result `timestamp_utc`: `2026-12-24T23:40:46Z`)
- Experiment ID: `cava-agent-memory-v2-2026-12-24` (schema `cava-agent-memory-v2-eval-v1`)
- Working name: **"Archive Recall v2: FTS5 line index + message archive notes, opt-in."**
- Branch: `research/cava-agent-memory-v2` (local only; **no push**)
- Base: `69da7eca`. Freeze commits: `61d86cc6` (prereg + eval harness + manifest + fixtures + contract tests), `b9553fc8` (baseline/v1 golden replay test fix).
- Result JSON: `research/results/agent_memory_v2_integrated.json` (55,150 bytes raw; raw SHA-256 `ee5c35ed6f6e709bb0085744f6da37ea11eff90b52df987e523c85c805b5fab8`; LF-normalized SHA-256 `831a6bf450d79e485e0b06d10f0d68ea2ec55e8fd5c0f0b63aa85198069cbcf7`)
- Environment: CPython 3.11.9, SQLite 3.45.1 (FTS5 available), Windows-10-10.0.26300-SP0, AMD64
- Frozen inputs untouched: prereg, eval script, manifest, fixtures, V1 artifacts, V2 golden baseline (`research/results/agent_memory_v2_baseline.json`) were **not** edited after the freeze.

## Gate decision: NO-GO

As recorded by the frozen harness (`decision` block of the result JSON):

| Gate | Description | Required arm(s) | Status |
|---|---|---|---|
| G1 | FTS5 recall/correctness | v2 | **FAIL** (only failed check: `top1_marker_hits_3_of_3` = 0/3) |
| G2 | Message archive notes capability | v2 | PASS |
| G3 | Compaction integration | v2 | PASS |
| G4 | Negative/isolation | v1, v2 | PASS (both arms) |
| G5 | Short-control overhead | v1 vs v2 | PASS |
| G6 | V1 equivalence/reopen/migration | baseline, v1, v2 | PASS (all three arms) |

- `decision.decision`: `NO-GO`; `reason`: `required gate(s) failed: G1`; `pending_arms`: `[]`.
- Claims allowed: `synthetic pre-registered gates only; no product/generalization/semantic-recall claim`.
- Determinism check recorded by the harness: `{"timestamp_only_volatile": true, "aggregation_repeat_matches": true}`.

## Implemented opt-in contract (product code)

All V2 behavior is gated behind `ConversationMemory(..., memory_engine=True, archive_v2=True)`. Default-off and V1-flag databases never create V2 objects.

- `src/atomzero/conversation_memory.py`
  - New constructor flag `archive_v2: bool = False`; effective only when `memory_engine` is also true (`self.archive_v2 = bool(self.memory_engine and archive_v2)`).
  - New `ARCHIVE_V2_SCHEMA`: `archive_lines_fts` FTS5 virtual table (one row per archived line: `session_id`, `ordinal`, `line_no`, `ref`, `kind` unindexed; `line` indexed with `unicode61`).
  - The table is created lazily only when `archive_v2` is enabled, and back-filled idempotently for pre-existing archive entries (`_backfill_archive_lines`, keyed by `(session_id, ordinal)`).
  - New archive entries are line-indexed on insert (`_index_archive_lines`).
  - `_fts_query` sanitizes user queries into safe FTS5 match expressions (quotes/prefix handling, hostile-query safe).
  - `_best_archive_line_fts` locates the best-ranked archive line for a query; `retrieve_archive` returns the bounded exact line slice around it (`[archive:<ref> lines A-B]` header + raw lines) with `max_chars` respected.
  - Message archive notes: `_message_note_candidates` / `_message_archive_note` extend note selection from tool-only entries to archived non-tool message entries; snippets are bounded (<= 240 chars per note, <= 600 total note chars, <= 600 archive section chars), deterministic, and refs resolve after reopen.
  - `compact()` adds resolvable message refs to `archive_refs` while preserving typed state and the recent request (V1 outputs stay unchanged when `archive_v2` is off).
- `src/atomzero/cava_agent.py`: **no change** (no public signature change). `CavaAgent.memory=...` continues to work unchanged.
- `tests/test_agent_memory_v2_archive_fts.py` (new, 8 tests): schema gating, exact-slice FTS recall, hostile query safety/determinism, session isolation, message-note context vs V1 control, compaction message refs + state preservation, idempotent V1->V2 migration, full line-index coverage.

## Exact integrated metrics / checks

### G1: FTS5 recall/correctness (v2 arm) — **FAIL**

Scenario `archive_fts_recall` (radius 1, `max_chars=600`, 3 questions, 3 decoy queries):

| Check | Value | Pass |
|---|---|---|
| `no_errors` | true (`errors: []`) | yes |
| `top1_marker_hits_3_of_3` | **0 hits (threshold 3)** | **no** |
| `decoy_top1_marker_0_of_3` | 0 | yes |
| `decoy_excerpts_nonempty_3_of_3` | 3 | yes |
| `slice_exact_all_recalled` | true (3/3 exact) | yes |
| `retrieval_chars_le_600` | true (236, 325, 216 chars) | yes |

Per-question detail (all three: marker present in the returned excerpt, exact expected slice returned, decoys clean):

| # | Query | Expected marker | Marker line | Slice returned | Exact | Chars | Top-1 line (first rendered line) |
|---|---|---|---|---|---|---|---|
| 0 | `harbor route ledger note harbor state` | HARBOR-ROUTE-917 | 137 | 136–137 (`arch-5d584bfd33d3`) | yes | 236 | `filler 0136 pulse quartz …` |
| 1 | `indexer shard handshake compatibility queue` | INDEXER-SHARD-208 | 61 | 60–62 (`arch-039cbd3b0e19`) | yes | 325 | `filler 0060 pulse quartz …` |
| 2 | `gateway token signed policy cache` | GATEWAY-TOKEN-331 | 322 | 321–322 (`arch-f4f4aabf35b9`) | yes | 216 | `filler 0321 pulse quartz …` |

**Failure analysis (recorded, not tuned):** the frozen harness computes `top1_line = parsed["top1"]`, which `parse_excerpt` defines as the *first body line of the rendered excerpt slice* (`research/agent_memory_v2_eval.py` L184, L569–L571). With the frozen scenario `radius=1`, the exact expected slice always starts at `marker_line - 1` (manifest `expected_slice_start` 136 / 60 / 321), so the first rendered line is always the leading filler line — regardless of which line the FTS ranker chose. The same harness also requires `slice_exact` (`body == exp_slice` in file order, L557–L562), so "exact slice" and "marker in first body line" are mutually exclusive for every question in this freeze (max achievable top-1 hits = 0 when `radius >= 1`). The retrieval itself hit the marker line and returned the exact expected slice 3/3, with 0/3 decoy marker hits and all char limits respected. This is a definitional interaction in the frozen harness, **not** a retrieval miss — but per the no-tuning rule the frozen decision **NO-GO stands for this version** (no post-hoc edits to harness, manifest, thresholds, or product excerpt format after seeing results). A corrected top-1 definition belongs in a new frozen version (e.g. V2.1), not in an edit of this freeze.

### G2: Message archive notes capability (v2 arm) — **PASS**

Scenario `message_note_recall` (v2 arm): all 12 checks pass.
- `message_note_present` true (2 message notes), `message_note_snippets_bounded` true, `message_note_snippets_match_archive` true, `message_note_ref_resolves_after_reopen` true, `message_note_fact_surfaced` true, `fact_retrievable` true, `all_note_refs_resolved` true, `context_deterministic_after_reopen` true.
- `total_note_chars` 283 <= 600; `archive_section_chars` 285 <= 600; per-note snippet <= 240 (bounded check true); `context_chars` 293.
- `prompt_tokens` 105 vs `flat_reference_tokens` 3850 (ratio 0.0273 <= 0.50) — `effective_prompt_le_050_flat_ref` true.
- V1 negative control (same scenario, `memory_engine=True` only): `message_note_present` false, `message_note_fact_surfaced` false (as required by the frozen gate).

### G3: Compaction integration (v2 arm) — **PASS**

Scenario `compaction_integration` (session `g3_compact`): all 10 checks pass.
- `typed_facts_7_of_7` true; `typed_record_count_after_reopen` 7; `typed_values_present_compact` true; `recent_request_preserved` true (marker `REF-Q7-COMPACT-2041`); `reopen_context_contains_typed_facts` true.
- `message_ref_in_archive_refs` true; `message_ref_resolves_after_reopen_exact` true; `archive_refs` has 6 refs (`arch-671791b08061`, `arch-32af7f643545`, `arch-38c2c89bbbc1`, `arch-787009d64c36`, `arch-1a78dc0673fc`, `arch-c2007aa82f72`).
- `compact_chars` 915 <= 1200; `compact_tokens` 229 <= 300.
- `repeat_compact_deterministic` true; `reopen_compact_deterministic` true; `no_errors` true.

### G4: Negative/isolation (v1 and v2 arms) — **PASS** (both arms)

Scenario `negative_isolation`: all 10 boolean checks true in both v1 and v2 arms — `no_match_zero_false_recalls`, `no_match_no_message_note`, `no_match_no_marker_leak`, `distractor_nonempty_2_of_2`, `distractor_no_marker_leak_or_top1`, `cross_session_no_marker_leak`, `hostile_no_exception`, `hostile_deterministic`, `hostile_no_marker_leak`, `no_errors`.
- 8 hostile queries exercised (`,`, `*`, `AND`, `NEAR`, `-x`, empty string, `title:("harbor" OR *) AND -NEAR`, an `İstanbul harbor` non-ASCII query): no exception, repeated output identical, no marker leak.

### G5: Short-control overhead (v1 formula) — **PASS**

Scenario `short_control` (session `g5_short`), `v1` vs `v2` arms:

| Channel | v1 tokens | v2 tokens | delta | max allowed delta | ok |
|---|---|---|---|---|---|
| `direct_context` | 25 (97 chars) | 25 (97 chars) | 0 | 8 | true |
| `session_prompt` | 42 (167 chars) | 42 (167 chars) | 0 | 8 | true |

Zero overhead on short sessions: V2 objects do not change context on short control transcripts.

### G6: V1 equivalence/reopen/migration — **PASS** (baseline, v1, v2 arms)

Scenario `v1_equivalence` re-runs the frozen V1 eval in a temp dir on V1 fixtures only:
- `baseline_golden_match` true (canonical sha256 `82225242ac2fa24195dbdf06b301159e2ca3ca3dfb82882dfaabaa8899c8673f`), `integrated_golden_match` true (canonical sha256 `8a885582195dfd1b8333edbf71b0004484493c9ac82c3c9e70fc562bc9f5561f`), `integrated_gate_decision` `PASS`, `v1_equivalence_passed` true, `no_errors` true.
- V1 frozen eval sha256 `d0aac3e4…bdd279`, V1 manifest sha256 `254905a2…e8ec90` (unchanged).
- `default_off_creates_no_v2_objects` true, `default_off_preserves_v1_schema` true; `v1_reopen_schema_unchanged` true, `v1_reopen_creates_no_v2_objects` true (V1-flag reopen never creates `archive_lines_fts`).
- v2 arm on a V1 DB: `v2_reopen_v1_db_ran` true, `v2_reopen_v1_db_has_v2_schema` true, `v2_reopen_idempotent_no_dup_rows` true.

## Determinism / repeat run

- Harness-internal determinism contract: `timestamp_only_volatile` true, `aggregation_repeat_matches` true (as recorded in the result JSON).
- Independent repeat of the full harness (second run to `tmp/agent_memory_v2_repeat.json`, same worktree/HEAD): identical `decision` (`NO-GO`), identical gate statuses, identical scenario checks; diff vs the committed result JSON is **15 fields**: 1 `timestamp_utc`, 7 `records_after[*].id`, 7 `records_after[*].valid_from` — all inside `arms.v2.scenarios.compaction_integration`. Those come from pre-existing `ConversationMemory.add_record` behavior (random record ids + creation timestamp), not from V2 code. No gate outcome, metric, or check differs.

## Frozen contract tests status (reported, not hidden)

- `tests/test_agent_memory_v2_eval_contracts.py`: **7 passed, 1 failed** — `test_baseline_and_v1_arms_replay_frozen_golden` (`tests/test_agent_memory_v2_eval_contracts.py:146`).
  - Cause: the test replays the `baseline` and `v1` arms and compares the full arm dict against the pre-integration golden (`research/results/agent_memory_v2_baseline.json`). That golden recorded the **freeze-time V2-implementation probe** embedded in the `v1_equivalence` scenario, which necessarily flips once V2 exists. Per arm, 6 fields differ: `v2_reopen_v1_db_has_v2_schema` (False→True), `v2_reopen_idempotent_no_dup_rows` (False→True), `v2_reopen_v1_db_ran` (False→True), `v2_reopen_sample_context` (absent→present), `v2_reopen_v1_db_error` (golden-only: `TypeError: ConversationMemory.__init__() got an unexpected keyword argument 'archive_v2'`), `v2_reopen_v1_db_pending` (golden-only: true).
  - This is a staging artifact of the freeze protocol (the golden pinned a "V2 not implemented yet" probe), not a V1 regression: the replay output for the actual V1 checks is byte-identical to the golden, and `--verify-only` returns `MANIFEST_OK`.
  - Per the no-tuning rule the frozen golden and contract test were **not** edited in this commit; the expected post-integration golden update belongs to a superseding freeze/version.
- `tests/test_agent_memory_eval_v1_contracts.py`: 8 passed (frozen V1 contracts remain green, as G6 requires).
- `python research/agent_memory_v2_eval.py --verify-only`: `MANIFEST_OK` (exit 0).
- `python research/agent_memory_v2_eval.py --self-test`: exit 0; environment ok, `archive_v2` present on product.

## Verification runs (this worktree, before commit)

| Command | Result |
|---|---|
| `pytest tests/test_agent_memory_v2_archive_fts.py -q` | 8 passed |
| `pytest tests/test_agent_memory_v2_eval_contracts.py -q` | 7 passed, 1 failed (`test_baseline_and_v1_arms_replay_frozen_golden`, see above) |
| `pytest tests/test_agent_memory_eval_v1_contracts.py -q` | 8 passed |
| `pytest tests/test_agent_memory_archive.py tests/test_cava_agent.py -q` | 35 passed (regressions) |
| `python research/agent_memory_v2_eval.py --verify-only` | `MANIFEST_OK`, exit 0 |
| `python research/agent_memory_v2_eval.py --self-test` | exit 0 |
| `python research/agent_memory_v2_eval.py --output research/results/agent_memory_v2_integrated.json` | exit 0; `decision=NO-GO` (see above) |
| Full harness repeat (diff check) | decision/gates/checks identical; 15 volatile fields (see Determinism) |

Frozen artifact hashes (SHA-256, raw / LF-normalized where different):

| Artifact | SHA-256 |
|---|---|
| `research/agent_memory_v2_eval.py` (63,024 B) | `718e824a3cb26cede537ac7cc8ff31b715ee361512eae27a6fba19ffb51e9e14` |
| `research/agent_memory_v2_eval_manifest.json` (22,584 B) | `9ca084ccdad1b6db51e8233bb248ed44f60e8e09171c68c17e2b513457d276af` (matches result `manifest.sha256`) |
| `docs/PREREG_CAVA_AGENT_MEMORY_V2.md` (12,440 B) | `9b042daf71aba7f7703a9aca4bbcd027ac97a5aee79f73765032df975578febc` |
| `tests/test_agent_memory_v2_eval_contracts.py` (8,014 B) | `31d96d9ff446f679aa78d7008d19be544bd86b535fdf36d1ae8661bc33eaa535` |
| `research/results/agent_memory_v2_baseline.json` (24,174 B) | raw `52305a061963291ff1acfa0ea72e52d0cb491fdb1ae211cebf17e64f050e7a50`; LF `c88729e4b20bde57d67d670e16246e8ce8459cfc722b41b273995ef44d2ef1e7` |

Product / test artifacts added or changed in this commit:

| File | SHA-256 (raw bytes) |
|---|---|
| `src/atomzero/conversation_memory.py` (58,400 B) | `4038add4b54b9fa04b824a0aa2fede439525e639108a89752fb61b00d213a6a3` |
| `tests/test_agent_memory_v2_archive_fts.py` (10,444 B) | `bbb8e0815047f8363a6c671a85cad60da9e02e81a96ea186509abd7fcaa7f203` |
| `research/results/agent_memory_v2_integrated.json` (55,150 B) | raw `ee5c35ed6f6e709bb0085744f6da37ea11eff90b52df987e523c85c805b5fab8`; LF `831a6bf450d79e485e0b06d10f0d68ea2ec55e8fd5c0f0b63aa85198069cbcf7` |

## Non-goals respected

- No LLM, network, Node, embeddings, vector DB, or third-party dependencies (stdlib `sqlite3` + FTS5, CPU-only).
- No edits to frozen V1 artifacts/fixtures; no changes to `records_fts`, `clusters_fts`, or typed extraction; no `CavaAgent` public signature change; no push.
- No threshold/harness/product tuning after seeing the frozen result.

## Conclusion and next step

The V2 opt-in contract works as designed on the frozen synthetic harness: message archive notes (G2), compaction integration (G3), negative/isolation (G4, both arms), short-control zero overhead (G5), and V1 equivalence/reopen/migration (G6, all arms) all pass. The single failing check (`G1 top1_marker_hits_3_of_3 = 0/3`) is caused by the frozen harness computing "top-1" as the first rendered line of the radius-1 exact slice, which structurally cannot be the marker line; retrieval correctness itself is 3/3 exact-slice with the marker present and 0/3 decoy leaks. The recorded decision for this frozen version is **NO-GO**, and the frozen artifacts stay as frozen.

Recommended next step (new work, new freeze): **Cava Agent Memory V2.1** — re-freeze with a corrected G1 top-1 definition (e.g. top-1 = the best-ranked FTS line reported by the retrieval layer, or recall = `marker_in_excerpt` + exact slice), and normalize/fix the post-integration golden replay contract (probe fields + `valid_from`/`id` volatility) so the contract suite is green at integration time. Do not resubmit this version as PASS.
