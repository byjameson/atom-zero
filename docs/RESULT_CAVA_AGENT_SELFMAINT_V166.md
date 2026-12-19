# RESULT: Cava Agent self-maintenance gate v166 - 1/1

Status 2026-12-19: v166 passed **1/1** in the bounded unattended session on a
Colab T4 endpoint exposed through a Cloudflare quick tunnel (`--protocol
http2`). The real fix passed. No capability claim follows.

- Base commit: `89041359`; `gate_loop --validate` reported `verdict: ok`
  before the run.
- Selector:
  `src/atomzero/routed.py:route_target:find:if any(term in low for term in SUPPORT):`.
- Hidden test: human-authored from the prepared candidate in
  `data/cava_selfmaint_v166/hidden/test_t1.py` (2 tests: an explicit identity
  question reaches the identity path; a plain support turn stays on base).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://beginning-tucson-subcommittee-worthy.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 172.9 s; model calls 3, edit steps 1, `diff_lines: 13`.
- Trace: baseline `1 failed, 1 passed`. The first edit returned an empty
  block (`ValueError: empty region block`); the repair round added an identity
  check before the support branch, and the hidden suite reported `2 passed`.
- Decision: record **1/1**.
- Product fix: the reference fix is applied to `src/atomzero/routed.py` (the
  support branch returns base only when no identity term is present) with a
  regression test in `tests/test_packaged_routed.py`.
- Real-issue tally after v166: **86/144** (v165 85/143, v166 1/1).

Artifacts: `data/cava_selfmaint_v166/results/`.
