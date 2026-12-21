# RESULT: Cava Agent self-maintenance gate v247 - 0/1

Status 2026-12-21: v247 failed **0/1** in the bounded unattended session on the
live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. The
first model edit was rejected by the region edit guard after 22 diff lines
(`passed=False`), and the repair round returned the same body rejected with
`ValueError: edit produced no change`; baseline and final hidden stayed at
3 failed / 3 passed. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `e917ad8c` (package commit `8ac6d485`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 3 failed / 3 passed,
  reference hidden 6 passed, selector resolved `(131, 134)` 4 lines, targeted
  `tests/test_jepa_rerank.py` 9 passed).
- Selector: `--replace-region
  src/atomzero/jepa_rerank.py:JEPAReranker.rerank:lines:131:134` (shallow copy
  + score assignment block). Contract: `JEPAReranker.rerank` must return
  independent deep copies of hits so mutating nested metadata/lists in
  returned hits cannot modify caller input, while preserving ordering, tie
  order, scores, `k` and lexical blend.
- Hidden tests: 6 collected tests in `data/cava_selfmaint_v247/hidden/test_t1.py`
  (nested dict, nested list, deeply nested containers, plus ordering/tie/score
  controls).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://yen-miss-leg-helps.trycloudflare.com`, `ATOMZERO_MODEL_TIMEOUT=120`,
  preflight `OK`.
- Wall time: task 148.4 s; wall 163.8 s; model calls 3, edit steps 2,
  `diff_lines: 22`; errors `["ValueError: edit produced no change"]`.
- Trace: baseline `3 passed, 3 failed`; plan; first raw (256 chars, duplicated
  ```python fence opener) unpacked to a dedented module-level
  `output = [] / for index in order:` snippet instead of the indented method
  body; applied edit (`selector lines:131:139`, `diff_lines: 22`) made the
  returned list contain duplicate entries (`['first','first','second','second']`)
  and hidden stayed `3 passed, 3 failed`; repair returned the same body ->
  `ValueError: edit produced no change`; final hidden `3 passed, 3 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (import `deepcopy` and use
  `item = deepcopy(hits[index])` instead of `dict(hits[index])`) is applied to
  `src/atomzero/jepa_rerank.py`; hidden tests placed in NEW separate file
  `tests/test_jepa_rerank_deepcopy.py` because existing
  `tests/test_jepa_rerank.py` defines its own `_embed` helper (collision
  avoided); targeted `tests/test_jepa_rerank.py
  tests/test_jepa_rerank_deepcopy.py` **15 passed**.
- Real-issue tally after v247: **111/225** (v246 111/224, v247 0/1).

Artifacts: `data/cava_selfmaint_v247/results/`.
