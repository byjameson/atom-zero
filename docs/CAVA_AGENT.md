# Cava Agent

**Cava Agent** is the name of the Atom Zero agent. It sits on three layers:

```text
Cava Agent
├── harness      research/structured_controller.py
│                 read_file / search / apply_patch / run_tests / finish
├── runtime      src/atomzero/agent_runtime.py
│                 sandboxed worktree, human-gated patches, skills
└── memory       src/atomzero/cava_agent.py
                  src/atomzero/conversation_memory.py
                  typed records, state transitions, context compiler
```

## Memory-backed API

```python
from atomzero.cava_agent import CavaAgent

agent = CavaAgent()
agent.observe("user", "3. seed bitmeden yayınlama")
agent.observe("user", "artık yayınlayabilirsin")
print(agent.context("yayın"))
```

The first turn creates an active `constraint`; the second supersedes it and
creates an active `decision`. The raw events remain for provenance, but the
context compiler only returns the current state.

## Status

- `CavaAgent` is the stable product facade; `AgentSession` remains the model /
  tool executor.
- Normal turns are delegated to `AgentSession.chat`; the user turn and the
  agent reply are recorded in memory.
- Cancel / revoke / permit transitions short-circuit the model: the state
  change is reported deterministically instead of asking a small model to
  regenerate it.
- Deterministic memory questions (`kısıtlar neler?`, `açık görevler`,
  `durum`) are answered from the state views without a model call.
- `ConversationMemory` is standalone and CPU-only (13 tests), including the
  dynamic tag/cluster/summary layer and the optional classifier hook.
- `TagClassifier` is a deterministic lexical baseline for proposing tags
  without a GPU (4 tests). An embedding/model classifier is the next step.
- `CavaAgent` adds the name, delegation, memory-backed context API, dynamic
  cluster helpers and deterministic memory queries (6 tests).
- Full context injection into the model prompt waits for the
  flat-transcript vs typed-memory model-in-the-loop comparison.

## Why no learned category network

The record types are a closed set (`task`, `constraint`, `decision`,
`preference`, `fact`) with open tags. State transitions are deterministic and
auditable. Semantic matching (FTS5, later embeddings) only chooses which
record a sentence refers to; it does not silently invent categories.
