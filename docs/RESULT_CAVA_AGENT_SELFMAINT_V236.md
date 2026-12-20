# RESULT: Cava Agent self-maintenance gate v236 - 0/1

Status 2026-12-21: v236 failed **0/1** in the bounded unattended session on
the live fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel.
For the `--replace-region ...:lines:101:103` selector both the model edit
(499-char raw) and the repair round spliced the full remaining loop body into
the selected region, producing duplicate/over-indented code; both were
rejected with `IndentationError: unexpected indent (<unknown>, line 118)`.
Hidden tests stayed at baseline 4 passed / 4 failed (`diff_lines: 0`). The
real reference fix is applied to the product. No capability claim follows
from this failure.

- Base commit: `3e9b2a45` (package commit `bf70df25`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 4 failed / 4 passed,
  reference hidden 8 passed, selector resolved `(101, 103)` 3 lines, targeted
  `tests/test_instruction_repair.py` 37 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/instruction_repair.py:_truncate_sentences:lines:101:103`
  (seen/chunk_start init and `_SENTENCE_END_RE.finditer` loop header).
  Contract: `_truncate_sentences` must treat sentence boundaries consistently
  with `atomzero.instruction_check.sentences` so decimals and URLs do not split
  sentences, while preserving standard sentence truncation, closing quotes,
  exact-count no-op and invalid-limit no-op behavior.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v236/hidden/test_t1.py` (decimal one-sentence, URL
  one-sentence, already-valid two/three-sentence decimal unchanged; controls
  for standard sentence truncation, question/exclamation marks, closing quote
  kept, exact-count/invalid-limit no-op plus check_reply).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://dressed-professional-tuning-summit.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 132.6 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["IndentationError: unexpected indent (<unknown>, line 118)",
  "IndentationError: unexpected indent (<unknown>, line 118)"]`.
- Trace: baseline `4 passed, 4 failed`; plan; first raw 499 chars started
  `seen = 0 / chunk_start = 0 / sentence_end = None / for match in
  _SENTENCE_END_RE.finditer(text):` and included copied loop statements ->
  edit raised IndentationError; repair raw identical -> IndentationError; final
  hidden `4 passed, 4 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (local `boundary = re.compile(r"[.!?]+
  (?=(?:[\"')\]\u2019\u201d])*(?:\s|$))")` and iterating `boundary.finditer(
  text)`) is applied to `src/atomzero/instruction_repair.py`; the 8 hidden
  tests are appended to `tests/test_instruction_repair.py` (**45 passed**).
- Real-issue tally after v236: **110/214** (v235 110/213, v236 0/1).

Artifacts: `data/cava_selfmaint_v236/results/`.
