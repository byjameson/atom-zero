# RESULT: Cava Agent self-maintenance gate v250 - 1/1 PASS

Status 2026-12-21: v250 **passed 1/1** in the bounded unattended session on the
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The model's
single edit moved the `_REFUSAL` guard ahead of the number-only arithmetic
block, and all 7 hidden tests passed on the first attempt with no repair round.
The real reference fix is applied to the product. A pass here records the
maintenance gate outcome only; no capability claim follows.

- Base commit: `e2a765dd` (package commit `44e8fc98`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 3 passed,
  reference hidden 7 passed, selector resolved `(126, 133)` 8 lines, targeted
  `tests/test_format_router.py` 15 passed).
- Selector: `--replace-region
  src/atomzero/format_router.py:route_format:lines:126:133` (number-only
  arithmetic through refusal check). Contract: `format_router.route_format`
  must return refusal/safety-filtered replies unchanged before applying
  number-only arithmetic, while still computing number-only answers when the
  reply is empty or non-refusal and preserving one-sentence, opener and normal
  arithmetic behavior.
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v250/hidden/test_t1.py` (4 refusal prompts kept
  unchanged; controls for arithmetic without refusal, empty reply arithmetic,
  non-number prompts/one-sentence/opener).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://mysimon-configurations-publicly-december.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 89.9 s; wall 105.1 s (run summary 114.6 s); model calls 2,
  edit steps 1, `diff_lines: 21`, errors `[]`.
- Trace: baseline `3 passed, 4 failed`; plan; model raw moved
  `if _REFUSAL.search(reply): return reply` above the `_NUMBER_ONLY` arithmetic
  block (with duplicated fence opener stripped by the agent); edit passed and
  hidden was `7 passed`; no repair needed.
- Decision: record **1/1 PASS**; task consumed.
- Product fix: the reference fix (refusal check before arithmetic, while
  preserving empty-reply arithmetic) is applied to
  `src/atomzero/format_router.py`; hidden tests placed in NEW separate file
  `tests/test_format_router_refusal_order.py`; targeted
  `tests/test_format_router.py tests/test_format_router_refusal_order.py`
  **22 passed** (7 hidden).
- Real-issue tally after v250: **112/228** (v249 111/227, v250 1/1 pass).

Artifacts: `data/cava_selfmaint_v250/results/`.
