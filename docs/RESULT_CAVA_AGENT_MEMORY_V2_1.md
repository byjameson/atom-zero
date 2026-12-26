# Result: Cava Agent Memory V2.1 — Archive Recall v2.1: centered-slice top-1 re-freeze (measurement-layer only)

- Date (local): **2026-12-26** (result `timestamp_utc`: `2026-12-26T11:39:40Z`)
- Experiment ID: `cava-agent-memory-v2-1-2026-12-25` (schema `cava-agent-memory-v2-1-eval-v1`)
- Working name: **"Archive Recall v2.1: centered-slice top-1 re-freeze with EOL-normalized pins and volatile-free recorded outputs."**
- Branch: `research/cava-agent-memory-v2-1` (local only; **no push**)
- Base: `91ffb3a5` (V2 result/closure). Freeze commit: `abbcc3cf` (prereg + eval harness + manifest + fresh fixtures + contract tests).
- Result JSON: `research/results/agent_memory_v2_1_integrated.json` (55,965 bytes raw; raw SHA-256 `f3324ab71a34c2ca8bf9b8d453861bafa5d3853b79f48a9938d977f03053a57e`; LF-normalized SHA-256 `23c7e14683cfc48a69d584379dcb433bec6114a1f395f5034ce1ad0928639a44`)
- Environment: CPython 3.11.9, SQLite 3.45.1 (FTS5 available), Windows-10-10.0.26300-SP0, AMD64
- Product code changed: **none** (measurement-layer re-freeze only; `src/` untouched on this branch).
- Frozen inputs untouched after freeze: prereg, eval script, manifest, fresh fixtures, contract tests were **not** edited after commit `abbcc3cf`.

## Gate decision: PASS

As recorded by the frozen harness (`decision` block of the result JSON):

| Gate | Description | Required arm(s) | Status |
|---|---|---|---|
| G1 | FTS5 recall/correctness (centered-slice top-1) | v2 | **PASS** (top-1 hits 3/3, decoy top-1 0/3) |
| G2 | Message archive notes capability | v2 | PASS (v1 negative control PASS) |
| G3 | Compaction integration | v2 | PASS |
| G4 | Negative/isolation | v1, v2 | PASS (both arms) |
| G5 | Short-control overhead | v1 vs v2 | PASS (delta 0/0) |
| G6 | V1 equivalence/reopen/migration | baseline, v1, v2 | PASS (all three arms) |

- `decision.decision`: `PASS`; `reason`: `G1-G6 all pass for every required arm`; `pending_arms`: `[]`.
- Claims allowed: `synthetic pre-registered gates only; no product/generalization/semantic-recall claim`.
- Harness determinism check: `{"timestamp_only_volatile": true, "aggregation_repeat_matches": true, "volatile_key_paths": ["/timestamp_utc"], "volatile_keys_only_timestamp": true, "scenario_volatile_scan_keys": ["id", "valid_from", "timestamp_utc"], "scenario_volatile_keys_max": 0}`.

## What V2.1 changes (measurement layer only)

- Corrected G1 top-1 definition: `top1_basis = "center_line_of_exact_centered_slice"` — top-1 is the center line of the exact returned radius-1 slice on the public `retrieve_archive` API, not the first rendered body line. Markers placed away from fixture edges (`marker_line - radius >= 1`, `marker_line + radius <= line_count`), so the centered slice is always exact and contains the marker as its center line.
- All frozen pins (eval script, manifest, fixtures, V1 artifacts) use **EOL-normalized (LF) SHA-256**, robust to `core.autocrlf=true` checkouts (the V2 freeze pinned raw bytes and broke under CRLF checkout).
- Volatile record fields (`id`, `valid_from`, `timestamp_utc`) are stripped from recorded scenario outputs; determinism invariants verified inside the run (`scenario_volatile_keys_max = 0`).
- Fresh fixtures and fresh scenario questions/markers (no reuse of V2 G1 fixtures or V1 fixtures for any G1/G2/G3/G4/G5 measurement; V1 fixtures used only for the mandated V1 equivalence check). See `research/fixtures/agent_memory_v2_1/` and manifest `fixtures` / `questions` mirror.

## Exact integrated metrics / checks

### G1: FTS5 recall/correctness (v2 arm) — **PASS**

Scenario `archive_fts_recall` (radius 1, `max_chars=600`, 3 questions, 3 decoy queries, `top1_basis = center_line_of_exact_centered_slice`):

| Check | Value | Pass |
|---|---|---|
| `no_errors` | true (`errors: []`) | yes |
| `top1_marker_hits_3_of_3` | **3 hits (threshold 3)** | **yes** |
| `marker_in_excerpt_3_of_3` | 3 hits | yes |
| `decoy_top1_marker_0_of_3` | 0 | yes |
| `decoy_excerpts_nonempty_3_of_3` | 3 | yes |
| `slice_exact_all_recalled` | true (3/3 exact) | yes |
| `retrieval_chars_le_600` | true | yes |

Per-question detail (all three: marker is the center line of the returned exact slice, top-1 = marker line):

| # | Query | Expected marker | Marker line | Slice returned | Exact | Top-1 line (center line) |
|---|---|---|---|---|---|---|
| 0 | `orbit relay ledger note state` | ORBIT-RELAY-482 | 185 | 184–186 | yes | `ORBIT-RELAY-482 orbit relay ledger note state line 0185 heartbeat cache probe` |
| 1 | `lattice shard handshake compatibility queue` | LATTICE-SIGNAL-615 | 237 | 236–238 | yes | `LATTICE-SIGNAL-615 lattice shard handshake compatibility queue line 0237 worker tick probe` |
| 2 | `beacon telemetry retention policy` | BEACON-DRIFT-729 | 211 | 210–212 | yes | `BEACON-DRIFT-729 beacon telemetry retention policy line 0211 checkpoint audit probe` |

Decoys (filler-only queries): 0 marker leaks in top-1, all excerpts non-empty 3/3.

### G2: Message archive notes capability (v2 arm) — **PASS**

Scenario `message_note_recall` (v2 arm): all 12 checks pass.
- `message_note_count` 2, `message_note_present` true, `message_note_snippets_bounded` true, `message_note_snippets_match_archive` true, `message_note_ref_resolves_after_reopen` true, `message_note_fact_surfaced` true, `fact_retrievable` true, `all_note_refs_resolved` true, `context_deterministic_after_reopen` true.
- `total_note_chars` 283 <= 600; `archive_section_chars` 285 <= 600; per-note snippet <= 240 (bounded true); `context_chars` 293.
- `prompt_tokens` 105 vs `flat_reference_tokens` 5005 (ratio 0.0210 <= 0.50) — `effective_prompt_le_050_flat_ref` true.
- V1 negative control (same scenario, `memory_engine=True` only): `message_note_present` false, `message_note_fact_surfaced` false, `message_note_count` 0 — as required by the frozen gate.

### G3: Compaction integration (v2 arm) — **PASS**

Scenario `compaction_integration` (session `g3_compact`): all checks pass.
- `typed_facts_7_of_7` true; `typed_record_count_after_reopen` 7; `typed_values_present_compact` true; `recent_request_preserved` true (marker `REF-V21-COMPACT-3117`); `reopen_context_contains_typed_facts` true.
- `message_ref_in_archive_refs` true; `message_ref_resolves_after_reopen_exact` true; `archive_refs` has 6 refs (`arch-671791b08061`, `arch-88c83c87299b`, `arch-38c2c89bbbc1`, `arch-787009d64c36`, `arch-82887e6d7bd9`, `arch-c2007aa82f72`).
- `compact_chars` 927 <= 1200; `compact_tokens` 232 <= 300.
- `repeat_compact_deterministic` true; `reopen_compact_deterministic` true; `no_errors` true.
- Recorded outputs are volatile-free: `records_after_volatile_keys_stripped` / `scenario_volatile_keys_max` 0.

### G4: Negative/isolation (v1 and v2 arms) — **PASS** (both arms)

Scenario `negative_isolation`: all 10 boolean checks true in both v1 and v2 arms — `no_match_zero_false_recalls`, `no_match_no_message_note`, `no_match_no_marker_leak`, `distractor_nonempty_2_of_2`, `distractor_no_marker_leak_or_top1`, `cross_session_no_marker_leak`, `hostile_no_exception`, `hostile_deterministic`, `hostile_no_marker_leak`, `no_errors`.
- 8 hostile queries exercised (`,`, `*`, `AND`, `NEAR`, `-x`, empty string, `title:("orbit" OR *) AND -NEAR`, a non-ASCII `İstanbul orbit` query): no exception, repeated output identical, no marker leak.

### G5: Short-control overhead (v1 formula) — **PASS**

Scenario `short_control` (session `g5_short`), `v1` vs `v2` arms:

| Channel | v1 tokens | v2 tokens | delta | max allowed delta | ok |
|---|---|---|---|---|---|
| `direct_context` | 25 (97 chars) | 25 (97 chars) | 0 | 8 | true |
| `session_prompt` | 42 (167 chars) | 42 (167 chars) | 0 | 8 | true |

Zero overhead on short sessions: V2 objects do not change context on short control transcripts.

### G6: V1 equivalence/reopen/migration — **PASS** (baseline, v1, v2 arms)

Scenario `v1_equivalence` re-runs the frozen V1 eval in a temp dir on V1 fixtures only:
- `baseline_golden_match` true (canonical sha256 `82225242ac2fa24195dbdf06b301159e2ca3ca3dfb82882dfaabaa8899c8673f`), `integrated_golden_match` true (canonical sha256 `8a885582195dfd1b8333edbf71b0004484493c9ac82c3c9e70fc562bc9f5561f`), `integrated_gate_decision` `PASS`, `v1_equivalence_passed` true, `no_errors` true (all three arms).
- V1 frozen eval sha256 `dd43305f4e55eb391cbde9291ba7e76e3abbeb199a34906f6ef319bbef539a42`, V1 manifest sha256 `af7764fcc2b1ef090293aa05bd7c453ebcd3ddb3f0555a752b929e3d166cc4cc` (unchanged, LF-normalized pins).
- `default_off_creates_no_v2_objects` true, `default_off_preserves_v1_schema` true; `v1_reopen_schema_unchanged` true, `v1_reopen_creates_no_v2_objects` true (V1-flag reopen never creates `archive_lines_fts`).
- v2 arm on a V1 DB: `v2_reopen_v1_db_ran` true, `v2_reopen_v1_db_has_v2_schema` true, `v2_reopen_idempotent_no_dup_rows` true.

## Determinism

- Harness-internal determinism contract all true: `timestamp_only_volatile`, `aggregation_repeat_matches`, `volatile_keys_only_timestamp`, `scenario_volatile_keys_max = 0`; `volatile_key_paths = ["/timestamp_utc"]`.
- Contract test `test_g1_scenario_is_deterministic_except_no_volatile_fields` passed: two independent G1 scenario runs on fresh temp DBs produce byte-identical canonical JSON.
- One frozen harness run only (`--output research/results/agent_memory_v2_1_integrated.json`), exit 0, `decision=PASS`; no post-result edits to frozen artifacts.

## Frozen contract tests status (reported, not hidden)

- `tests/test_agent_memory_v2_1_eval_contracts.py`: **9 passed in 9.73s** (9 tests: manifest verification/pins, tampering rejection, CLI `--verify-only`/`--self-test`, gate thresholds/decision rule, fresh-fixture pins/bounds/leakage controls, G1 centered top-1 recall on fresh fixtures 3/3, G1 determinism, V1 equivalence/golden/reopen controls, manifest contract invariants).
- `tests/test_agent_memory_eval_v1_contracts.py`: **8 passed in 7.45s** (frozen V1 contracts remain green, as the prereg requires).
- `tests/test_agent_memory_archive.py` + `tests/test_cava_agent.py`: **27 passed in 2.62s** (product regressions).
- `tests/test_agent_memory_v2_eval_contracts.py` (pre-existing V2 freeze, untouched): **5 failed, 3 passed** — all failures are the V2 manifest's **raw-byte** sha pins vs CRLF checkout (`raw f65564d1…` vs pinned LF `718e824a…`), the exact defect V2.1 fixes with LF-normalized pins; V2 files unchanged on this branch. Not a V2.1 regression.

## Verification runs (this worktree, before commit)

| Command | Result |
|---|---|
| `python -m py_compile research/agent_memory_v2_1_eval.py tests/test_agent_memory_v2_1_eval_contracts.py` | exit 0 |
| `python -m pytest tests/test_agent_memory_v2_1_eval_contracts.py -q` | 9 passed in 9.73s |
| `python -m pytest tests/test_agent_memory_eval_v1_contracts.py -q` | 8 passed in 7.45s |
| `python -m pytest tests/test_agent_memory_archive.py tests/test_cava_agent.py -q` | 27 passed in 2.62s |
| `python research/agent_memory_v2_1_eval.py --manifest research/agent_memory_v2_1_eval_manifest.json --verify-only` | `MANIFEST_OK`, exit 0 |
| `python research/agent_memory_v2_1_eval.py --manifest research/agent_memory_v2_1_eval_manifest.json --self-test` | exit 0 (manifest verification ok; environment ok) |
| `python research/agent_memory_v2_1_eval.py --manifest research/agent_memory_v2_1_eval_manifest.json --output research/results/agent_memory_v2_1_integrated.json` | exit 0; `decision=PASS` |

Frozen artifact hashes (SHA-256, LF-normalized; all pins in manifest/PREREG):

| Artifact | SHA-256 |
|---|---|
| `research/agent_memory_v2_1_eval.py` (66,582 B) | `d00852e816de0ad903b25b84af5ea2e4186362ffe1dffaa4995da91df90da3aa` |
| `research/agent_memory_v2_1_eval_manifest.json` (22,208 B) | `c16b59d9ae343f2c69f68e9b9b9999b0d11c5c766ab323279d70dc8432272bbe` |
| `docs/PREREG_CAVA_AGENT_MEMORY_V2_1.md` (10,253 B) | `0dacf8ea2ffb8be527b8acd685ac577a8040060eaf8b8f637118d84735cf22da` |
| `tests/test_agent_memory_v2_1_eval_contracts.py` (12,271 B) | `f4045aec5b13d943909ad31d165b4390c7c6d3850a37cd032dec5fe9538a820a` |
| `research/results/agent_memory_v2_1_integrated.json` (55,965 B) | raw `f3324ab71a34c2ca8bf9b8d453861bafa5d3853b79f48a9938d977f03053a57e`; LF `23c7e14683cfc48a69d584379dcb433bec6114a1f395f5034ce1ad0928639a44` |

## Non-goals respected

- No LLM, network, Node, embeddings, vector DB, or third-party dependencies (stdlib `sqlite3` + FTS5, CPU-only).
- No product code changes; no edits to frozen V1 artifacts/fixtures; no edits to V2 artifacts/fixtures/golden; no push.
- No threshold/harness/product tuning after seeing the frozen result; fresh fixtures and fresh questions/markers for G1–G5; single frozen harness run.

## Conclusion and next step

V2.1 resolves the definitional artifact that made V2 NO-GO: with the corrected centered-slice top-1 criterion and fresh fixtures, the frozen harness records **PASS** for all six gates (G1–G6) across all required arms, with a fully deterministic, volatile-free result JSON and green contract suites (V2.1 9/9, V1 8/8). Claims remain limited to the synthetic pre-registered gates.

Recommended next step: treat V2 as **re-frozen/superseded by V2.1 PASS** on this branch; next track work — new JEPA round planning with fresh E10 (after Round13 NO-GO), StreamFT and agent iteration, and optionally merging `research/cava-agent-memory-v2-1` after user review (no push performed).
