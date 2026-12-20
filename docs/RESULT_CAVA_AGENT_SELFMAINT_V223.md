# RESULT: Cava Agent self-maintenance gate v223 - 0/1

Status 2026-12-21: v223 failed **0/1** in the bounded unattended session on
the fresh Colab T4 endpoint exposed through a Cloudflare quick tunnel. For the
whole-function `--replace ...:detect_copy_request` selector both the model
edit and the repair returned a function with a renamed parameter and altered
annotation (`def detect_copy_request(text: str) -> Optional[str]`), rejected
with `ValueError: signature changed`; hidden stayed at baseline 3 passed /
5 failed (`diff_lines: 0`). The real reference fix is applied to the product.
No capability claim follows.

- Base commit: `24a585ec` (package commit `affc41d9`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 5 failed / 3 passed,
  reference hidden 8 passed, selector resolved the 34-line function, targeted
  `tests/test_copy_router.py` 39 passed before hidden append).
- Selector: `--replace src/atomzero/copy_router.py:detect_copy_request`
  (complete top-level function). Contract: `detect_copy_request` must run
  question/analysis/copy-intent checks on bracket-stripped text
  (`_BRACKET_RE.sub(" ", text)`), preserving rejection of real
  questions/summaries, valid bracket copy requests, trailing copy-after-pairs
  requests, format detection, and malformed-input handling.
- Hidden tests: 8 collected tests in
  `data/cava_selfmaint_v223/hidden/test_t1.py` (4 bracket-pair prompts with
  `?`/`summary`/`explain`/JSON format asserting kv/json detection and routed
  answer; 1 pair value containing `copy these pairs` not falsely handled;
  1 real questions/summaries rejection control; 1 valid bracket/trailing/JSON
  copy control; 1 malformed/bad-input control).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://seminars-les-bid-annotation.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (fresh endpoint warm after
  health).
- Wall time: task 131.5 s; model calls 3, edit steps 2, `diff_lines: 0`;
  errors `["ValueError: signature changed", "ValueError: signature changed"]`.
- Trace: baseline `3 passed, 5 failed`; plan; first model raw 463 chars
  defined `detect_copy_request(text: str) -> Optional[str]` with bracket-
  stripped checks; edit rejected signature changed; repair raw 406 chars
  repeated renamed-signature function; repair rejected signature changed;
  final hidden `3 passed, 5 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (`check_text = _BRACKET_RE.sub(" ", text)`;
  run `_is_question(check_text)`, `_ANALYSIS_RE.search(check_text)`, and
  `_COPY_INTENT_RE.search(check_text)`) is applied to
  `src/atomzero/copy_router.py`; the 8 hidden tests are appended to
  `tests/test_copy_router.py` (**47 passed**).
- Real-issue tally after v223: **104/201** (v222 104/200, v223 0/1).

Artifacts: `data/cava_selfmaint_v223/results/`.
