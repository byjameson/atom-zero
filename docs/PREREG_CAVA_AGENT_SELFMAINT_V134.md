# Pre-registration: Cava Agent self-maintenance gate v134

Frozen 2026-12-16, before the v134 hidden test package is committed and
before any run. v1-v133 tasks are not reused. This is a single-region
gate.

Drafting column note: no model draft was used; the hidden test is
human-authored from the prepared candidate.

## Protocol

- Agent: `research/cava_function_agent.py`, `MAX_NEW=2048` at the client;
  strict region semantics, bounded repair rounds, 600 s budget.
- Base: detached worktree of the prereg commit that adds this package.
- Selector: `src/atomzero/neural_embedder.py:NeuralReranker.embed:find:return torch.cat(rows, dim=0)`.
- Hidden tests are copied into the run worktree by `run_gate.py` as
  `tests/test_prepared_<short>_t1.py` before the run.
- Model: Qwen2.5-Coder-14B-Instruct over a VPS-relayed Colab T4 endpoint,
  preflight `/health` + `/generate`, `ATOMZERO_MODEL_TIMEOUT=120`.
- One plan call, one region edit, bounded repair round(s) per budget.
- Launched through `research/unattended_loop.py` in a bounded multi-gate
  session with `--cleanup-cmd`.

## Task

### NeuralReranker.embed crashes on an empty text list

`NeuralReranker.embed` in `src/atomzero/neural_embedder.py` collects one tensor
per batch and returns `torch.cat(rows, dim=0)`. With an empty input list the
loop never runs and `torch.cat` raises
`ValueError: torch.cat(): expected a non-empty list of Tensors`, so a caller
that embeds an optional or empty candidate set crashes instead of getting an
empty matrix.

Replace the selected `return torch.cat(rows, dim=0)` statement so an empty
input returns an empty tensor and a non-empty input keeps the existing
concatenated result.

## Decision bands

| passes | decision |
|---:|---|
| 1 | the real fix passes |
| 0 | blocker |
