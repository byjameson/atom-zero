# PREREG - Cava Agent Memory V2: Archive Recall v2 (Frozen Pre-Registration)

- Freeze date (UTC): **2026-12-24**
- Experiment ID: `cava-agent-memory-v2`
- Working name: **"Archive Recall v2: FTS5 line index + message archive notes, opt-in."**
- Branch: `research/cava-agent-memory-v2`
- Based on main HEAD: `69da7eca`
- Freeze commit discipline: this document, `research/agent_memory_v2_eval.py`, `research/agent_memory_v2_eval_manifest.json`, fresh fixtures under `research/fixtures/agent_memory_v2/`, and `tests/test_agent_memory_v2_eval_contracts.py` are committed as a freeze commit **before any `archive_v2` product code is written**.
- Evaluation status at freeze: **V2 product code NOT implemented**. Only baseline / v1 / flat-reference bookkeeping may be run at freeze. The v2 arm is recorded as `PENDING_INTEGRATION`; no PASS is claimed.
- V1 artifacts listed below are **FROZEN** and must not be edited, re-scored as new capability, or used as V2 fixtures. V1 fixtures are used only for equivalence/regression checks.

## 1. Frozen harness pins (self-contained, deterministic)

| Artifact | SHA-256 |
|---|---|
| `research/agent_memory_v2_eval.py` (eval script) | `718e824a3cb26cede537ac7cc8ff31b715ee361512eae27a6fba19ffb51e9e14` |
| `research/agent_memory_v2_eval_manifest.json` (manifest) | `9ca084ccdad1b6db51e8233bb248ed44f60e8e09171c68c17e2b513457d276af` |
| `tests/test_agent_memory_v2_eval_contracts.py` (contracts, added in freeze commit) | see manifest/commit; pinned by git freeze commit |

The manifest pins the eval script SHA-256, every V2 fixture SHA-256/length/line count/marker, thresholds, questions, expected markers, arm definitions, required environment (CPython version, SQLite version, FTS5 availability), and the V1 frozen reference hashes. Marker substrings are asserted absent from all question/constraint text in the manifest verification step. Required environment failure or manifest/artifact mismatch yields `BLOCKED`/`INVALID`, never PASS.

### Fresh V2 fixtures (never V1 data)

| Fixture | Path | Bytes | Lines | SHA-256 |
|---|---|---:|---:|---|
| `archive_gateway_long` | `research/fixtures/agent_memory_v2/archive_gateway_long.txt` | 33775 | 322 | `f4f4aabf35b9e147ed08fe91bf4aade991627ba9a17391926190f1e7261c0643` |
| `archive_harbor_long` | `research/fixtures/agent_memory_v2/archive_harbor_long.txt` | 14370 | 137 | `5d584bfd33d325d1c8ea36a430cb2e69f7de528072fd53719eb0c9c110d84f69` |
| `archive_indexer_long` | `research/fixtures/agent_memory_v2/archive_indexer_long.txt` | 31576 | 301 | `039cbd3b0e196c5f29ac4a5ca032b3c2f1fc31f462cd97cc792fb6e66dca7414` |
| `compact_tool_142` | `research/fixtures/agent_memory_v2/compact_tool_142.txt` | 14910 | 142 | `32af7f64354548b001869520bc492fe5df838752edf1f67879648815fc982f50` |
| `distractor_trace` | `research/fixtures/agent_memory_v2/distractor_trace.txt` | 10185 | 97 | `3e84d4cce4f1e41ae5562d30fd30d8d4c97a53d931d0172dcd260ab536c94d26` |
| `session_b_trace` | `research/fixtures/agent_memory_v2/session_b_trace.txt` | 5775 | 55 | `0dfa4a2eab222f70ff73e9f7ef1afeb4eda3efcb354c24af385e20f59c79e3de` |

### Frozen V1 reference artifacts (read-only; verified by SHA-256 before eval)

| Frozen V1 path | SHA-256 |
|---|---|
| `docs/PREREG_CAVA_AGENT_MEMORY_V1.md` | `ba75818f67e49ada4bc07923636f54dbf9ba24f178299b87042d29806a244131` |
| `docs/RESULT_CAVA_AGENT_MEMORY_V1.md` | `21903b4578d07ff5d9ebf8c6723dd14763e78eb1ba7abb7497726eae6d7b5339` |
| `research/agent_memory_eval.py` | `d0aac3e48366993522086c70c448af3d084ec45d785978f154c6c8bd25bdd279` |
| `research/agent_memory_v1_eval_manifest.json` | `254905a249f261e154280e4fc10ec1cf132efdcc29970138ebbc75eacee8ec90` |
| `tests/test_agent_memory_eval_v1_contracts.py` | `78bf38a0ff3f0ea12e2e31d31da35cc5cb8d6c98a334cb16aa16e1d59f7e507e` |
| `research/results/agent_memory_v1_baseline.json` | `f3ffd60747c446d8310f996b960d0e3e9a1960bddb86c29b1144ea3e00b767ae` |
| `research/results/agent_memory_v1_integrated.json` | `1a7404488c994c849215c6f529dac0caec9751576a99f5d1345c598cd9deea07` |
| `research/fixtures/agent_memory_v1/build_log.txt` | `21c099c6509ee58ce353a123907f859c5208d967d0fbe4237bced78a6ee2c503` |
| `research/fixtures/agent_memory_v1/config_dump.txt` | `4bc4b47c007af0110870613ec232a1df640f9872e1575623b959307968d13fd9` |
| `research/fixtures/agent_memory_v1/deploy_log.txt` | `bf09e3f145e7a50a3e85459540a76a4e4df58e3402504cb17e1fd4baefde3833` |
| `research/fixtures/agent_memory_v1/test_log.txt` | `2d76799f65f2aaece40bec4c4077f965f4a3a29f1e557bbef8c3018e509e0122` |

`tests/test_agent_memory_eval_v1_contracts.py` SHA-256: `78bf38a0ff3f0ea12e2e31d31da35cc5cb8d6c98a334cb16aa16e1d59f7e507e`. Existing V1 contract tests must stay green at freeze and after V2 integration; they are run explicitly because the V2 harness is stdlib-only and separate from pytest.

V1 equivalence goldens (frozen synthetic V1 eval rerun in a temp dir on unchanged `69da7eca` code, `timestamp_utc`/paths stripped before canonical hashing):
- baseline scenarios canonical SHA-256: `82225242ac2fa24195dbdf06b301159e2ca3ca3dfb82882dfaabaa8899c8673f`
- integrated scenarios canonical SHA-256: `8a885582195dfd1b8333edbf71b0004484493c9ac82c3c9e70fc562bc9f5561f`
- integrated gate decision: `PASS`

## 2. Frozen V2 product scope (to implement only after this freeze commit)

Single new default-off flag on `ConversationMemory`, e.g. `archive_v2: bool = False`; active only when `memory_engine=True AND archive_v2=True`. Existing default `memory_engine=False` stays default; V1 behavior is unchanged when the flag is off.

1. **Archive FTS5 line index**
   - New SQLite virtual table (working name `archive_lines_fts`) over `archive_entries` lines with deterministic row key `(ordinal, line_no)` and frozen tokenizer configuration.
   - Deterministic ranking with ordinal tie-break; tokens sanitized/parameterized `MATCH` so hostile/operator queries (`,`, `*`, `AND`, `NEAR`, `-x`, empty, Turkish dotted `İ`, etc.) never raise and remain deterministic.
   - `retrieve_archive` contract unchanged: same dict shape, exact line-slice text equals selected lines, `retrieval_chars <= 600`.
   - Idempotent backfill for pre-existing V1 DBs; repeat reopen creates no duplicate rows; default-off/V1-flag reopen leaves schema unchanged and creates no V2 tables.
2. **Message archive notes**
   - Extend note selection (currently `_archive_rows(..., tool_only=True)` in `conversation_memory.py`) to include archived non-tool message entries (messages already live in `archive_entries` through event insertion; verify in implementation).
   - Per-note snippet <= 240 chars; total note chars <= 600; deterministic selection; message refs resolvable after reopen.
   - Compaction integration preserves typed facts and the recent request; adds at least one resolvable message ref to `archive_refs`; compact <= 1200 chars / <= 300 tokens; repeat+reopen deterministic.
3. **Reopen/migration determinism**
   - Default-off creates no archive/FTS tables; V1-flag reopen leaves schema unchanged; V2 flag on a V1 DB builds the index idempotently.
4. **Explicit non-goals**
   - No LLM, network, Node, embeddings, vector DB, or third-party dependencies (stdlib `sqlite3` + FTS5, CPU-only).
   - No edits to any frozen V1 artifact or fixture; no changes to `records_fts`, `clusters_fts`, or typed extraction; no `CavaAgent` public signature change.
   - No product, generalization, semantic-recall, or real-user-data claim.

## 3. Frozen synthetic V2 eval arms

| Arm | Initialization | Role |
|---|---|---|
| `baseline` | `memory_engine=False` | default-off baseline |
| `v1` | `memory_engine=True`, `archive_v2` absent/off | V1 archive recall |
| `v2` | `memory_engine=True`, `archive_v2=True` | V2 opt-in capability (PENDING at freeze) |
| `flat_transcript_reference` | none | full flat transcript reference for token ratios only |

All arms run on fresh V2 fixtures only. V1 fixtures are used solely for the G6 equivalence regression. No cherry-picking across arms or questions.

## 4. Frozen gates and thresholds

- **G1 FTS recall/correctness (v2 arm)**: top-1 marker line hits 3/3; decoy top-1 marker 0/3; exact slice bounds for all 3 recalled queries; `retrieval_chars <= 600`; decoy excerpts non-empty; no errors.
- **G2 Message notes capability (v2 arm)**: fact appears only in an early non-tool message in a long transcript; v1 arm negative control fails message-note check (`message_note_present == False`); v2 has message note present, refs resolve after reopen, snippet <= 240 chars per note, total note chars <= 600, archive section chars <= 600, fact surfaced and retrievable, effective prompt <= 0.50x flat transcript reference, deterministic after repeat/reopen.
- **G3 Compaction integration (v2 arm)**: typed facts preserved 7/7; recent request preserved; >=1 message ref in `archive_refs` resolving after reopen to exact lines; compact <= 1200 chars and <= 300 tokens; repeat+reopen compact deterministic; typed fact retrievable through probe query.
- **G4 Negative/isolation (v1 and v2 arms)**: no-match queries 0 false recalls, no message note, no marker leak, no error; distractor-only excerpts non-empty with no decoy marker top-1; cross-session query against session B never returns session A markers; hostile queries (`,`, `*`, `AND`, `NEAR`, `-x`, empty, `title:("harbor" OR *) AND -NEAR`, `İstanbul harbor`) no exception, deterministic, no marker leak.
- **G5 Short-control overhead (v1 formula)**: for both `direct_context` and `session_prompt`, `token_delta_v2_minus_v1 <= max(8, ceil(0.10 * v1_tokens))`. Primary G5 result is the delta/limit pair.
- **G6 V1 equivalence/reopen/migration (baseline, v1, v2 arms)**: V1 frozen eval rerun on V1 fixtures matches pinned baseline/integrated canonical hashes and integrated decision PASS; default-off creates no archive/FTS/V2 objects and stays within V1 schema; V1-flag reopen leaves schema unchanged; V2-flag reopen of a V1 DB builds the V2 index idempotently with no duplicate rows; existing `tests/test_agent_memory_eval_v1_contracts.py` remain green.

Thresholds are also machine-readable in `research/agent_memory_v2_eval_manifest.json` under `thresholds` and `limits`.

## 5. Decision rule

- **PASS** only if G1-G6 all pass for their required arms in the frozen harness with deterministic outputs (except `timestamp_utc`) and V1 frozen artifact verification succeeds.
- **PARTIAL** only if capability/negative/regression gates G1, G2, G3, G4, G6 pass but G5 (short-control overhead) is the sole failing gate.
- **NO-GO** if any of G1, G2, G3, G4, or G6 fails.
- **INVALID** for manifest/runner/determinism contract violation; **BLOCKED** if required environment (CPython/SQLite/FTS5) is missing or frozen hashes mismatch.
- No cherry-picking, no post-hoc threshold edits, no re-scoring V1 fixtures as V2 capability.

## 6. Baseline-before-integration protocol

1. Validate environment (CPython, SQLite version, FTS5 availability) and verify manifest + frozen V1 hashes; failure yields BLOCKED/INVALID with no evaluation claim.
2. On unchanged `69da7eca` code, run baseline + v1 arms and flat reference bookkeeping. Since `archive_v2` does not exist yet, record the v2 arm as `PENDING_INTEGRATION` (never fabricate a v2 result).
3. Write baseline/v1 outputs under `research/results/agent_memory_v2_*.json` with the freeze commit's harness/manifest SHA pins.
4. Then implement `archive_v2` in `src/atomzero/conversation_memory.py` only.
5. Rerun all arms (baseline/v1/v2/flat) with the frozen harness and evaluate G1-G6; write final results and any RESULT doc without tuning gates or fixtures.
6. Run `pytest tests/test_agent_memory_v2_eval_contracts.py tests/test_agent_memory_eval_v1_contracts.py -q` and the E2E commands recorded in the manifest; any failure is reported, not hidden.

## 7. No-tuning / E2E / claim limits

- The eval script, manifest, fixtures, gates, thresholds, questions, and expected markers are frozen at this commit. Any later change invalidates the preregistration and requires a new freeze/version; do not tune on results.
- E2E check: run harness `--self-test`, `--verify-only`, full all-arms run, repeat run determinism check, contract tests, and V1 frozen test suite after integration.
- All results are synthetic CPU-only harness evidence. No product claim, no generalization claim, no semantic-recall claim, no real-user data. V1 narrow synthetic PASS remains the only merged V1 claim; V2 is not claimed PASS at freeze.
