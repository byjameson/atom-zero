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
  `durum`, `öncelik sırası`) are answered from the state views without a model
  call.
- `AgentSession` accepts an opt-in `context_provider`;
  `wire_session_context()` connects typed memory to the model prompt.
  Deterministic commands do not call the provider, and provider failures fall
  back to the plain prompt.
- Model-in-the-loop comparison on six state-tracking cases: typed context
  **6/6**, flat transcript **2/6** with the local 1.5B model. Small,
  prompt-specific evidence, not a general memory claim.
- `MemoryExtractor` lets the model propose typed records under a closed JSON
  schema; proposals are validated, capped and never written or transitioned
  automatically.
- `priority.py` ranks tasks deterministically from explicit priority tags,
  state, age and due tags; `CavaAgent.ranked_tasks()` and the `öncelik` query
  expose the score and its reasons. The model may propose a priority, but the
  score is rule-based and auditable.
- `ConversationMemory` is standalone and CPU-only, including the dynamic
  tag/cluster/summary layer and the optional classifier hook.
- `TagClassifier` is a deterministic lexical baseline for proposing tags
  without a GPU. An embedding/model classifier is a later step.

## Why no learned category network

The record types are a closed set (`task`, `constraint`, `decision`,
`preference`, `fact`) with open tags. State transitions are deterministic and
auditable. Semantic matching (FTS5, deterministic hybrid, optional local
MiniLM embeddings) only chooses which record a sentence refers to; it does not
silently invent categories.
