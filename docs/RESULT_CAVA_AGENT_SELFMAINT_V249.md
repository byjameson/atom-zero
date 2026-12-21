# RESULT: Cava Agent self-maintenance gate v249 - 0/1

Status 2026-12-21: v249 failed **0/1** in the bounded unattended session on the
live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both
the first edit and the repair returned prompt-echo fence noise with no Python
body (`ValueError: empty region block` twice); baseline and final hidden stayed
at 3 passed / 6 failed with `diff_lines: 0`. The real reference fix is applied
to the product. No capability claim follows.

- Base commit: `11094db4` (package commit `4d6fda66`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 3 passed,
  reference hidden 9 passed, selector resolved `(35, 42)` 8 lines, targeted
  `tests/test_jepa_rerank.py` 9 passed).
- Selector: `--replace-region
  src/atomzero/jepa_rerank.py:JEPAReranker.__init__:lines:35:42` (lexical
  weight validation through assignment block). Contract:
  `JEPAReranker.__init__` must accept `lexical_weight` only as `None` or a
  non-bool finite numeric value in `[0,1]`, raising `ValueError` for booleans,
  strings, non-numeric objects, non-finite values and out-of-range values,
  while preserving valid weights and other constructor checks.
- Hidden tests: 9 collected tests in `data/cava_selfmaint_v249/hidden/test_t1.py`
  (invalid weight rejection + valid/constructor controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://yen-miss-leg-helps.trycloudflare.com`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 287.3 s; wall 302.4 s; model calls 3, edit steps 2,
  `diff_lines: 0`; errors `["ValueError: empty region block",
  "ValueError: empty region block"]`.
- Trace: baseline `3 passed, 6 failed`; plan; first raw was a 1,200-char
  prompt-echo of repeated ```python fenced openers; edit rejected
  `empty region block`; repair same body rejected `empty region block`; final
  hidden `3 passed, 6 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (guard `lexical_weight is not None` with
  `isinstance(lexical_weight, bool)` / `not isinstance(..., (int, float))`
  checks raising `ValueError`) is applied to `src/atomzero/jepa_rerank.py`;
  hidden tests placed in NEW separate file
  `tests/test_jepa_rerank_lexical_weight.py` because existing
  `tests/test_jepa_rerank.py` defines its own `_embed` helper (collision
  avoided); targeted `tests/test_jepa_rerank.py
  tests/test_jepa_rerank_deepcopy.py
  tests/test_jepa_rerank_lexical_weight.py` **24 passed**.
- Real-issue tally after v249: **111/227** (v248 111/226, v249 0/1).

Artifacts: `data/cava_selfmaint_v249/results/`.
