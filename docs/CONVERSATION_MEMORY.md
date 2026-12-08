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
characters; the next step is a model-in-the-loop comparison.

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

`tests/test_conversation_memory.py` - 13 tests:

- constraint extraction and context;
- task cancellation leaves no open task;
- permission supersedes a constraint;
- user/agent source separation;
- duplicate constraint merge;
- FTS search;
- invalid transition rejected;
- context character budget.

## Not yet wired into the agent

This slice is standalone and CPU-only; `agent_runtime` still uses its existing
session memory. The next step is an opt-in context provider in `AgentSession`
after a flat-transcript vs typed-memory comparison on held-out multi-turn
scenarios (constraint recall, stale-state errors, token count, latency).
