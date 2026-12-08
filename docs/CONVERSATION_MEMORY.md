# Conversation memory: typed state over the raw transcript

The agent needs to keep *what was said* separate from *what is currently
true*. `src/atomzero/conversation_memory.py` is the first implementation slice:

- append-only events with `source` = user / agent / tool;
- typed records (`task`, `constraint`, `decision`, `preference`, `fact`);
- explicit state transitions with history (no deletion);
- SQLite FTS5 for semantic candidate lookup;
- `context()` compiles a small working set instead of replaying the transcript.

## Schema

```text
events(id, session_id, ts, source, role, text, hash, meta)
records(id, session_id, type, key, value, state, confidence,
        source_event, supersedes, valid_from, valid_to, evidence, tags)
transitions(id, record_id, from_state, to_state, event_id, ts, reason)
edges(src, dst, kind, weight)          # supersedes/supports/contradicts
records_fts(record_id, key, value, tags)
```

## States

```text
task:        open -> in_progress -> done
                        \-> blocked
                        \-> cancelled
constraint:  active -> superseded | revoked
decision:    active -> superseded
preference:  active -> superseded
fact:        active -> superseded
```

Terminal states keep `valid_to` and a transition row, so "why was this
cancelled?" is always answerable.

## Example

```python
from atomzero.conversation_memory import ConversationMemory

memory = ConversationMemory(":memory:")
memory.add_turn("s", "user", "3. seed bitmeden yayınlama")
memory.add_turn("s", "user", "artık yayınlayabilirsin")
print(memory.context("s"))
```

The first turn creates an active constraint; the second supersedes it and
creates an active `decision`. The raw events remain, but the compiled context
contains only the current state.

## Design choices

- **Closed types, open tags.** Unlimited new top-level categories cause
  category explosion. New types require a review/merge step.
- **Deterministic transitions.** The small model may extract records, but it
  does not silently move states. Ambiguous references are left pending rather
  than guessed.
- **Source separation.** A user constraint is not the same as an agent claim;
  `source` and `evidence` are stored on every record.
- **No deletion.** Superseded/revoked records stay for audit and provenance.
- **Context compiler, not full replay.** Only active constraints, open tasks,
  recent decisions/preferences and query-relevant records enter the prompt.

## Synthetic comparison

`research/eval_conversation_memory.py` runs six deterministic multi-turn
scenarios (constraint after distractors, task after distractors, cancelled
task, permission supersede, user constraint vs agent status, duplicate
constraint). The flat baseline keeps the last six turns (800-char cap); the
typed context is compiled with the same cap.

| context | correct scenarios | avg chars |
|---|---:|---:|
| flat transcript (last 6 turns) | 1/6 | 170.0 |
| typed memory + compiler | **6/6** | 86.5 |

This is a synthetic context-budget benchmark, not a model evaluation. It shows
that the compiler keeps the active constraint/task while using fewer
characters.

## Model-in-the-loop comparison (2026-12-09)

`research/eval_memory_model.py` asks the same six state questions twice to a
real local model: once with the full flat transcript and once with the
compiled typed context. Greedy decoding, 48 new tokens, local
`byjameson/atom-zero-1.5b` (Qwen2-family 1.5B base). The score requires the
current value to be present and the stale value to be absent.

| context | correct | mean prompt tokens |
|---|---:|---:|
| flat transcript | 2/6 | 103.7 |
| typed memory + compiler | **6/6** | **95.5** |

The typed context won on cancelled tasks, revoked rules and permit-then-new-
constraint cases. Raw JSON: `research/results/memory_model_compare.json`.
Caveats: six hand-written cases, one 1.5B model, one prompt template and a
single greedy run. This is evidence that the compiler helps state tracking,
not a broad memory benchmark and not a claim of general superiority.

Two real bugs surfaced while building this comparison and are fixed: a
constraint sentence such as "Never use paid GPUs" was also stored as a
decision/task because of broad verb matching, and "Cancel that rule" could
not resolve a pronoun reference to the latest constraint. Both now have
regression tests.

## Agent integration

`AgentSession` accepts an opt-in `context_provider`: a callable that receives
the user text and returns a compiled context string. Normal chat turns prepend
it to the model prompt; deterministic tool commands never call it, and a
provider failure falls back to the plain prompt. `CavaAgent` exposes
`wire_session_context()` to connect its typed memory to an attached session:

```python
agent = CavaAgent(session=session)
agent.wire_session_context()
```

The model-facing context omits internal record IDs and duplicate
`RELEVANT` entries; IDs remain available through `memory.context(...,
include_ids=True)` for tooling.

## Model-assisted proposals

`src/atomzero/memory_extractor.py` lets a local model *propose* typed records
without giving it write access. The model must return a JSON array of
`{type, value, confidence}` objects; the parser accepts only the five closed
core types, clamps confidence, deduplicates, caps the list, and fails closed on
malformed output. Any `id`, `state`, timestamp or transition field is ignored.

```python
from atomzero.cava_agent import CavaAgent
from atomzero.memory_extractor import MemoryExtractor

agent = CavaAgent(extractor=MemoryExtractor(generator=local_model))
proposals = agent.propose_records("Asla ücretli GPU açma")
# nothing is written; a human or a deterministic rule decides what to keep
```

This is the hybrid boundary: AI proposes categories and records, deterministic
code owns state transitions and validation.

## Task importance

`src/atomzero/priority.py` gives tasks a deterministic importance score from
explicit signals, not a model guess:

- `priority:critical` 4.0, `priority:high` 3.0, `priority:normal` 2.0,
  `priority:low` 1.0;
- `+0.5` for `blocked` or `in_progress`;
- up to `+1.0` for age (30 days);
- `due:YYYY-MM-DD` tags add urgency (`+2.0` overdue, `+1.5` within a day,
  `+1.0` within three days, `+0.5` within a week).

`add_turn` attaches a priority tag when the user says "kritik", "acil",
"high priority" and similar. `CavaAgent.ranked_tasks()` returns sorted copies
with `score` and `reasons`; `memory_answer("öncelik sırası")` prints the same
ranking without a model call. Ties break by oldest record, then id. The input
records are never mutated.

## Dynamic layer (AI-proposed categories)

The core types stay closed, but records can carry open tags and be grouped
into clusters with a summary:

```text
records      typed core (task/constraint/decision/preference/fact)
tags         open topic labels, e.g. "release", "nebius", "seed-23"
clusters     name + summary + confidence + source
members      cluster_id <-> record_id
edges        record part_of cluster
```

`propose_cluster(..., source="classifier")` lets a classifier or the model
*propose* a category; it does not change core state. `consolidate(min_size=3)`
groups records sharing a non-generic tag and creates an extractive summary.
Raw records are never deleted.

An optional classifier can tag records automatically:

```python
memory = ConversationMemory(classifier=lambda text: ["release"] if "yayın" in text else [])
memory.add_turn("s", "user", "yayınlamayı bekle")
memory.consolidate("s", min_size=3)
```

```python
record = memory.add_record("s", "constraint", "release", "all seeds first")
memory.add_tag(record, "release")
memory.propose_cluster("s", "release-policy", [record],
                       summary="Release only after all seeds finish.")
print(memory.context("s", "release"))
```

## Tests

`tests/test_conversation_memory.py` - 15 tests:

- constraint extraction and context;
- task cancellation leaves no open task;
- permission supersedes a constraint;
- user/agent source separation;
- duplicate constraint merge;
- FTS search;
- invalid transition rejected;
- context character budget;
- constraint text is not duplicated as a task/decision;
- "Cancel that rule" revokes the latest constraint.
