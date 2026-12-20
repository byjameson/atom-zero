# RESULT: Cava Agent self-maintenance gate v201 - 0/1

Status 2026-12-20: v201 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The first
model request hit a read timeout (endpoint `/health` 200 but generation
stalled), and the repair model returned fence-only empty blocks rejected
with `ValueError: empty region block` (`diff_lines: 0`). The real reference
fix is applied to the product. No capability claim follows.

- Base commit: `d0148506` (package commit `72d736c7`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 3 passed,
  reference hidden 9 passed, selector span `(228,229)`, targeted
  `tests/test_skills.py` 24 passed).
- Selector: `--replace-region
  src/atomzero/skills.py:execute_skill:lines:228:229` (complete return
  statement; contract: turn every provider generator exception into a truthy
  `provider_error` using class-name fallback for empty `str(exc)` so `_emit`,
  `execute_chain`, and CLI report failure, preserving success/template/
  missing-provider/empty-answer behavior).
- Hidden tests: 9 collected tests in
  `data/cava_selfmaint_v201/hidden/test_t1.py` (4 empty-message exception
  types set truthy provider_error; empty failure fails emit+chain; CLI exits
  1 with JSON error; success control; non-empty message preserved;
  template/no-provider/empty-answer controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://naples-christmas-related-leone.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`; `/health` stayed 200 while
  the first generation request timed out.
- Wall time: task 320.9 s; model calls 2, edit steps 2, `diff_lines: 0`,
  errors `[RuntimeError: model request failed: The read operation timed out,
  ValueError: empty region block]`.
- Trace: baseline `3 passed, 6 failed`; plan; first edit failed with model
  read timeout; repair model returned fence-only empty blocks, repair failed
  with `ValueError: empty region block`; final hidden report stayed
  `3 passed / 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`failure = str(exc) or
  type(exc).__name__`; return reply/provider_error using failure) is applied
  to `src/atomzero/skills.py`; the hidden tests are added to
  `tests/test_skills.py` (33 passed).
- Real-issue tally after v201: **96/179** (v200 96/178, v201 0/1).

Artifacts: `data/cava_selfmaint_v201/results/`.
