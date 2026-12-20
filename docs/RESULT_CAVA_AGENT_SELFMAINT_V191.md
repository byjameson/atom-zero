# RESULT: Cava Agent self-maintenance gate v191 - 0/1

Status 2026-12-20: v191 failed **0/1** in the bounded unattended session on a
fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. Both
model/repair edits returned module-level blocks instead of a single
`retrieval_confidence` function and were rejected by the shape guard
(`return paths decreased (2 -> 1); final return/raise removed`, `diff_lines:
0`). The real reference fix is applied to the product. No capability claim
follows.

- Base commit: `4bd0dec6` (package commit `e04260de`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 6 failed / 1 passed,
  reference hidden 7 passed, targeted `tests/test_doc_memory.py` 42 passed).
- Selector: `--replace src/atomzero/doc_memory.py:retrieval_confidence`
  (top-level, lines 406-441; contract: treat non-finite `rerank_score`
  values NaN or +/-inf including numeric strings as zero for winning hit and
  runner-up before score/margin, preserving finite-score and empty-hit
  behavior).
- Hidden tests: 7 collected tests in
  `data/cava_selfmaint_v191/hidden/test_t1.py` (4 non-finite top-score
  cases; 2 non-finite runner-up margin cases; finite/invalid/empty control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://spreading-cooperative-evans-brian.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK`.
- Wall time: task 283.0 s; model calls 3, edit steps 2, `diff_lines: 0`.
- Trace: baseline `1 passed, 6 failed`; plan; model output included
  prompt-echo/prose and module imports, edit failed with
  `ValueError: shape check failed: return paths decreased (2 -> 1); final
  return/raise removed`; repair model returned a full module block and
  failed the same shape check; final hidden report stayed `1 passed /
  6 failed`. `stderr_tail` also shows a cp1254 `UnicodeEncodeError` while
  `cava_function_agent.main` prints the model text containing U+FFFD at
  exit (the run already exited 1 and wrote results/summary; worth guarding
  output encoding separately in the agent tool).
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (add `math.isfinite` guards setting
  non-finite top score and runner-up to `0.0` in `retrieval_confidence`) is
  applied to `src/atomzero/doc_memory.py`; the hidden tests are added to
  `tests/test_doc_memory.py` (51 passed across test_doc_memory.py +
  test_jepa_doc_memory.py).
- Real-issue tally after v191: **93/169** (v190 93/168, v191 0/1).

Artifacts: `data/cava_selfmaint_v191/results/`.
