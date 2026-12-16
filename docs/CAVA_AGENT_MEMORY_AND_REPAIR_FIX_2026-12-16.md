# Region agent memory and repair-selector hardening (2026-12-16)

## v73 endpoint OOM

Gate v73 failed 0/1 because both edit/repair `/generate` requests returned
HTTP 500. `/content/server.log` on the Colab runtime showed:

```
torch.OutOfMemoryError: CUDA out of memory. Tried to allocate 2.08 GiB.
GPU 0 has a total capacity of 14.56 GiB of which 93.81 MiB is free.
```

The model server's 4-bit Qwen2.5-Coder-14B process had cached nearly all T4
memory after earlier sessions (sandbox requests), and the edit prompt for v73
crossed the free-memory threshold during `scaled_dot_product_attention`.

## Server changes (`kaggle/cava_14b_server.py`)

- `_inputs()` tokenizes, and if a prompt exceeds 4096 tokens keeps the first
  3000 and last 1096 tokens (system/issue head + task contract tail) so the
  attention matrix stays bounded.
- `generate()` catches `torch.cuda.OutOfMemoryError`, returns HTTP 503 with a
  clear `CUDA out of memory (prompt_tokens=...)` detail, and always deletes
  inputs/output plus calls `gc.collect()` and `torch.cuda.empty_cache()`.
- The runtime is restarted fresh with
  `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` before the next session.

## Agent changes (`research/cava_function_agent.py`)

1. **Repair selector re-anchor (P0):** after a `replace_region` edit is
   applied, `edit["selector"]` is updated to `lines:<start>:<end>` covering the
   replacement block (`region_line_span`, `_line_region`, `region_source` and
   `replace_region` support `lines:` selectors). A repair round can now re-edit
   the same region even though the original `find:` text was replaced.
2. **Target-function task graph:** `build_graph` now receives
   `target_graph_source(full_text, name, class_name)` (dedented target
   function) instead of the whole module, so graph regions describe the target
   function rather than the module's first function/method.
3. **Prompt budget caps:** issue 1800, plan 1000, tests 2400, file context 4200,
   failing assertions 800, full test error 1200, previous body 2000, helper
   source 2400, graph 1400, task contract 1500 chars. This keeps edit/repair
   prompts well below the T4 memory failure threshold.
4. **Correct previous-body label:** repair prompts now say
   `Previous applied body (tests still fail; improve it)` when the prior edit
   applied, and `Previous rejected body (do not repeat it)` only when the prior
   step raised.
5. The named-helper auto-include from `CAVA_AGENT_HELPER_CONTEXT_FIX_2026-12-16.md`
   is kept (v73 did not exercise it because generation OOMed).

## Tests

Added to `tests/test_region_edit.py`:

- `test_region_lines_selector_supports_repair_reanchoring`
- `test_target_graph_source_and_previous_status_label`
- `test_prompt_block_caps_keep_repair_prompt_compact`

Verification: `python -m pytest tests/test_region_edit.py tests/test_guards.py
tests/test_real_issue_regressions.py tests/test_escalation.py
tests/test_improvement.py -q` -> **290 passed**.


## v76 follow-up: timeout and concurrent-generation OOM

v76's edit request timed out twice at 120 s while the server was still
generating up to 2048 new tokens; the repair request then arrived while that
generation was still running and received HTTP 503 because two generations
competed for the remaining T4 memory.

`kaggle/cava_14b_server.py` now adds:

- `MAX_PROMPT_TOKENS = 3072` with `PROMPT_HEAD_TOKENS = 2048` (2048 head +
  1024 tail) to bound prefill activations.
- `MAX_NEW_TOKENS = 1024`: `/generate` clamps `max_new_tokens` to
  `min(req.max_new, 1024)` so a worst-case generation finishes within the
  120 s client timeout on the T4.
- A module-level `threading.Lock` serializes `/generate` requests so a
  timed-out client request cannot overlap a retry/repair request and trigger
  a concurrent-generation OOM.

The existing `torch.cuda.OutOfMemoryError` -> HTTP 503 mapping and per-request
`gc.collect()` / `torch.cuda.empty_cache()` remain.


## Session v78-v83 follow-up (2026-12-16)

The v78-v83 session (server at `f30bb123`) showed repeated initial-edit
timeouts (v79 510.5 s, v80 473.0 s, v82 repair timeout at 304.8 s) and three
model failures where the first edit did not map invalid timestamps and the
repair returned a `def` helper that the region validator rejected (v78, v81)
or timed out (v82). Hardening after the session:

- `kaggle/cava_14b_server.py`: `MAX_NEW_TOKENS = 512` (reference fixes are
  65-186 tokens; bounded 120 s client timeout), `_inputs()` now runs inside
  the `try`/`finally` cleanup scope (OOM -> 503 instead of 500, cache cleared),
  and `RuntimeError` messages containing out-of-memory map to HTTP 503.
- `research/cava_function_agent.py`: `MODEL_ATTEMPTS = 1` (a timed-out request
  no longer spends a second 120 s attempt; repair gets the budget), the
  applied-but-failing repair hint now explicitly forbids `def`/`class`/helper
  definitions, hidden-test prompt cap raised to 3000 chars (v78's 2662-char
  hidden test lost its last four assertions at 2400), graph cap 1200 and
  previous-body cap 1600 keep prompts inside the 3072-token server cap.
- Regression tests: `tests/test_region_edit.py` checks the no-helper hint and
  full hidden-test visibility up to 3000 chars.


## Session v83-v86 follow-up (2026-12-16)

After the v78-v83 failure analysis (`tmp/agent_failure_patterns_2026-12-16.md`),
the agent prompts were hardened further (commit `12984f44`):

- `REGION_SYSTEM` and `CONTRACT` now require catching `ValueError` and
  `TypeError` inline when the issue asks for an invalid/missing-value fallback,
  returning the contract's exact fallback, and never emitting a helper `def`
  for parsing.
- The applied-but-failing repair hint repeats the inline catch requirement and
  forbids `def`/`class`/helper definitions.
- `tests/test_region_edit.py` covers these prompt instructions.

The v83-v86 session used the hardened `MAX_NEW_TOKENS=512` server with the
new prompts: v84, v85 and v86 passed on the first edit (2 calls each, 58-73 s)
while v83 failed (missing `datetime` import plus untouched `[:10]` truncation;
repair repeated the identical block and produced no change). Tally after v86:
42/64; no capability claim follows.


## Session v90-v98 follow-up (2026-12-16)

The timestamp and parser gates exposed two more prompt gaps:

- v92 (0/1) dropped the default `str(now or time.strftime(...))` branch and
  failed the preserved-token check twice (`diff_lines: 0`).
- v93 (0/1) added `or quote is not None` before `quote` was initialized,
  causing `UnboundLocalError`; the repair repeated the identical block and was
  rejected as no change.

Commit `b71fbfb1` adds to `REGION_SYSTEM`: initialize each variable inside the
block before use, never read a variable before its first assignment. The
repair prompt now also emits an UnboundLocalError-specific hint to initialize
new variables before the loop or branch. `tests/test_region_edit.py` covers
both instructions (42 passed with `tests/test_guards.py`).

Unrelated CI maintenance: the workflow's unpinned `tokenizers` install picked
up 1.0.0, whose removal of `Tokenizer.token_to_id`/`Tokenizer.encode` broke 40
legacy training tests. `pyproject.toml` now pins `tokenizers>=0.15,<1`; the
following CI run passed. See `docs/CI_TOKENIZERS_PIN_2026-12-16.md`.

