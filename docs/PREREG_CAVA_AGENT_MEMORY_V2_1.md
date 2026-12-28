# PREREG - Cava Agent Memory V2.1: Archive Recall v2.1 (Re-freeze)

- Freeze date (UTC): **2026-12-25**
- Experiment ID: `cava-agent-memory-v2-1-2026-12-25`
- Working name: **"Archive Recall v2.1: centered-slice top-1 re-freeze with EOL-normalized pins and volatile-free recorded outputs."**
- Branch: `research/cava-agent-memory-v2-1`
- Based on main HEAD: `91ffb3a5` (V2 integration commit; product code unchanged by V2.1)
- Freeze commit discipline: this document, `research/agent_memory_v2_1_eval.py`, `research/agent_memory_v2_1_eval_manifest.json`, fresh fixtures under `research/fixtures/agent_memory_v2_1/`, and `tests/test_agent_memory_v2_1_eval_contracts.py` are committed as a freeze commit **before the single frozen harness run**. No edits to any frozen V1/V2 artifact or fixture.

## Why V2.1 exists (measurement-layer re-freeze only)

The frozen V2 harness (`research/agent_memory_v2_eval.py`, NEVER edited) recorded NO-GO with only `G1 top1_marker_hits_3_of_3 = 0/3` failing while `marker_in_excerpt = 3/3`, `slice_exact = 3/3`, decoy top-1 marker hits `0/3`. Root cause: V2 defined top-1 as the FIRST rendered line of the radius-1 centered slice, which is structurally the leading neighbour line, not the hit line. V2.1 changes ONLY the measurement layer:

1. distinct experiment id, schema and eval script; frozen V1/V2 artifacts are read/verified only and never edited;
2. G1 top-1 = centered line of the exact centered slice returned by the public `retrieve_archive` API (`top1_basis = center_line_of_exact_centered_slice`, recorded per question); slice/excerpt/length/decoy criteria unchanged; markers are pinned away from fixture edges so the centered slice is unclamped;
3. EOL-normalized (LF) sha256 pins for every frozen artifact and fixture, so a CRLF checkout never invalidates a freeze pin;
4. volatile-free recorded outputs: per-run `id` / `valid_from` fields of typed records are projected out (`records_after_volatile_keys_stripped`), so repeated full runs are byte-stable except `timestamp_utc`.

Product code is NOT changed by V2.1. Fresh V2.1 fixtures and questions are used; V2 fixtures are referenced only through frozen V2 pins. The V1 equivalence goldens were re-measured on the V2.1 freeze baseline (post-V2-integration code at `91ffb3a5`) because the V2 freeze predated V2 integration.

## 1. Frozen harness pins (self-contained, deterministic)

| Artifact | SHA-256 |
|---|---|
| `research/agent_memory_v2_1_eval.py` | `d00852e816de0ad903b25b84af5ea2e4186362ffe1dffaa4995da91df90da3aa` |
| `research/agent_memory_v2_1_eval_manifest.json` | `c16b59d9ae343f2c69f68e9b9b9999b0d11c5c766ab323279d70dc8432272bbe` |

The manifest pins the eval script SHA-256, every V2.1 fixture SHA-256/length/line count/marker, thresholds, questions, expected markers, arm definitions, required environment (CPython version, SQLite version, FTS5 availability), determinism contract, and V1 frozen reference hashes. Marker substrings are asserted absent from all question/constraint text in the manifest verification step. Required environment failure or manifest/artifact mismatch yields `BLOCKED`/`INVALID`, never PASS.

### Fresh V2.1 fixtures (never V1/V2 data)

| Fixture | Path | Bytes | Lines | SHA-256 |
|---|---|---:|---:|---|
| `archive_beacon_long` | `research/fixtures/agent_memory_v2_1/archive_beacon_long.txt` | 35331 | 380 | `7864573c9861c2e6d78d8cc8b170db235a89006bde2ab7b1ab7ba588144d6206` |
| `archive_lattice_long` | `research/fixtures/agent_memory_v2_1/archive_lattice_long.txt` | 39058 | 420 | `9b222f2c31a81c360e4ce2a88353eaa4736b70c5ce56d342409307cb8b709acd` |
| `archive_orbit_long` | `research/fixtures/agent_memory_v2_1/archive_orbit_long.txt` | 33465 | 360 | `0e87f8793bc46a04df7142ea776b6abf266b1e2930a274e50d8572fdfff87ce6` |
| `compact_tool_210` | `research/fixtures/agent_memory_v2_1/compact_tool_210.txt` | 19530 | 210 | `88c83c87299b8195c97c1f9cc856783b2165e81a0d7fbf0d51c04d6b2311e543` |
| `distractor_trace` | `research/fixtures/agent_memory_v2_1/distractor_trace.txt` | 11160 | 120 | `3868a244b37e76ad045816006630d8c721eda95c833772bb18bf1fd1742bfa28` |
| `session_b_trace` | `research/fixtures/agent_memory_v2_1/session_b_trace.txt` | 5952 | 64 | `9e9b9157e65703d04518d7d7b110157b83b24bb6669ad25bd603e2b314fdb7a2` |

Pinned fixture markers: archive_beacon_long (BEACON-DRIFT-729 line 211), archive_lattice_long (LATTICE-SIGNAL-615 line 237), archive_orbit_long (ORBIT-RELAY-482 line 185); G2 message-note marker `GLACIER-BAY-7741`; G3 recent request marker `REF-V21-COMPACT-3117`. Marker lines are constrained by the manifest verification to satisfy `1 <= marker_line - radius` and `marker_line + radius <= line_count` (radius = 1), and each marker must occur exactly once in its fixture.

## 2. Frozen scope

- Product code is NOT changed: `src/atomzero/conversation_memory.py` and `src/atomzero/cava_agent.py` at commit `91ffb3a5` (the V2 integration) are used as-is.
- No edits to any frozen V1 artifact or fixture; V1 fixtures are used only for G6 equivalence/regression.
- No LLM, network, Node, embeddings, vector DB, or third-party dependencies (stdlib `sqlite3` + FTS5, CPU-only).
- No product, generalization, semantic-recall, or real-user-data claim.

## 3. Frozen synthetic V2.1 eval arms

| Arm | Initialization | Role |
|---|---|---|
| `baseline` | `memory_engine=False` | default-off baseline |
| `v1` | `memory_engine=True` | V1 archive recall, V2 flag off |
| `v2` | `memory_engine=True`, `archive_v2=True` | V2 opt-in capability |
| `flat_transcript_reference` | none | full flat transcript reference for token ratios only |

All arms run on fresh V2.1 fixtures only. V1 fixtures are used solely for the G6 equivalence regression. No cherry-picking across arms or questions.

## 4. Frozen gates and thresholds

- **G1 FTS5 recall/correctness (v2 arm)**: centered-slice top-1 marker line hits 3/3 (`top1_basis = center_line_of_exact_centered_slice`); decoy top-1 marker 0/3; exact slice bounds for all 3 recalled queries; `retrieval_chars <= 600`; decoy excerpts non-empty; no errors. Radius pinned to 1; exactly 3 questions and 3 decoy queries.
- **G2 Message archive notes capability (v2 arm)**: message note present; snippet <= 240 chars; snippets match archive; ref resolves after reopen; fact surfaced; total note chars <= 600; archive section chars <= 600; effective prompt <= 0.50x flat transcript reference; fact retrievable; all note refs resolved; context deterministic after reopen; v1 arm negative control (`message_note_present == False`); no errors.
- **G3 Compaction integration (v2 arm)**: typed facts 7/7; recent request preserved; message ref in archive refs; message ref resolves after reopen exact; compact <= 1200 chars and <= 300 tokens; repeat+reopen compact deterministic; no errors.
- **G4 Negative/isolation (v1 and v2 arms)**: no-match queries 0 false recalls, no message note, no marker leak; distractor-only excerpts non-empty 2/2 with no marker leak/top-1; cross-session query against session B never returns session A markers; hostile queries (`,`, `*`, `AND`, `NEAR`, `-x`, empty, `title:("orbit" OR *) AND -NEAR`, `Istanbul orbit` with dotted I) no exception, deterministic, no marker leak; no errors.
- **G5 Short-control overhead (v1 formula)**: for both `direct_context` and `session_prompt`, `delta_v2_minus_v1 <= max(8, ceil(0.10 * v1_tokens))`.
- **G6 V1 equivalence/reopen/migration (baseline, v1, v2 arms)**: V1 frozen eval rerun matches pinned baseline/integrated canonical hashes and integrated decision PASS; default-off creates no V2 objects and stays within V1 schema; V1-flag reopen leaves schema unchanged; V2-flag reopen of a V1 DB builds the V2 schema idempotently with no duplicate rows; existing `tests/test_agent_memory_eval_v1_contracts.py` must remain green.

V1 equivalence goldens (re-measured on the V2.1 freeze baseline; timestamp_utc/volatile record keys stripped before canonical hashing):
- baseline scenarios canonical SHA-256: `82225242ac2fa24195dbdf06b301159e2ca3ca3dfb82882dfaabaa8899c8673f`
- integrated scenarios canonical SHA-256: `8a885582195dfd1b8333edbf71b0004484493c9ac82c3c9e70fc562bc9f5561f`
- integrated gate decision: `PASS`

Thresholds are also machine-readable in `research/agent_memory_v2_1_eval_manifest.json` under `thresholds` and `limits`.

## 5. Decision rule

- **PASS** only if G1-G6 all pass for their required arms in the frozen harness with deterministic outputs (except `timestamp_utc`) and frozen artifact verification succeeds.
- **PARTIAL** only if capability/negative/regression gates G1, G2, G3, G4, G6 pass but G5 (short-control overhead) is the sole failing gate.
- **NO-GO** if any of G1, G2, G3, G4, or G6 fails.
- **INVALID** for manifest/runner/determinism contract violation; **BLOCKED** if required environment (CPython/SQLite/FTS5) is missing or frozen hashes mismatch.
- No cherry-picking, no post-hoc threshold edits, no re-scoring V1 fixtures as V2.1 capability.

## 6. Run protocol

1. Freeze commit first (this document, eval script, manifest, fresh fixtures, contract tests).
2. Run contract tests (no tuning of frozen files).
3. Run the frozen harness ONCE after the freeze commit, writing `research/results/agent_memory_v2_1_integrated.json`:
   `python research/agent_memory_v2_1_eval.py --manifest research/agent_memory_v2_1_eval_manifest.json --output research/results/agent_memory_v2_1_integrated.json`
4. Verify determinism invariants in the result (`determinism_check`), record exact gate results in `docs/RESULT_CAVA_AGENT_MEMORY_V2_1.md` without re-tuning gates, fixtures, or thresholds.
5. Run `pytest tests/test_agent_memory_v2_1_eval_contracts.py tests/test_agent_memory_eval_v1_contracts.py -q`.

## 7. No-tuning / E2E / claim limits

- The eval script, manifest, fixtures, gates, thresholds, questions, and expected markers are frozen at this commit. Any later change invalidates the preregistration and requires a new freeze/version; do not tune on results.
- E2E check: contract tests, harness `--self-test` and `--verify-only`, single full run, determinism contract verification, V1 frozen contract test suite.
- All results are synthetic CPU-only harness evidence. No product claim, no generalization claim, no semantic-recall claim, no real-user data.
