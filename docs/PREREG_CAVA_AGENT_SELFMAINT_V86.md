# Pre-registration: Cava Agent self-maintenance gate v86

Frozen 2026-12-16, before the v86 hidden test package is committed and before any
run. v1-v85 tasks are not reused. This is a **single-region constructor-ownership**
gate on `src/atomzero/tag_classifier.py` `TagClassifier.__init__`.

Drafting column note: no model draft was used; the hidden test is
human-authored from the constructor-alias audit following the v44 registry
ownership fixes and `research/issue_finder.py` conventions.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client
  (server memory cap applies), strict region semantics, bounded repair rounds,
  600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector:
  `src/atomzero/tag_classifier.py:TagClassifier.__init__:find:self.examples = examples`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120` in the
  session.
- One plan call, one region edit, bounded repair round(s) per agent budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### tag_classifier.py `TagClassifier.__init__` deep-copies the caller examples

`TagClassifier.__init__` in `src/atomzero/tag_classifier.py` stores the
caller-supplied `examples` dict by reference (`self.examples = examples`).
Mutating the caller's dict or any nested example list after construction
silently changes the classifier's training data and later `fit()` centroids.
This is the same constructor-alias class of defect fixed for the registry
constructors in v44.

Required behavior:

- In `TagClassifier.__init__`, replace only the `self.examples = examples`
  statement with a deep copy of `examples` (for example import `deepcopy` from
  `copy` and assign `self.examples = deepcopy(examples)`).
- Keep the `threshold` argument and the `idf`/`centroids` initialization and
  `fit`/`predict_tags` behavior unchanged.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
