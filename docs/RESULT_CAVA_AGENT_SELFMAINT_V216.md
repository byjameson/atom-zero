# RESULT: Cava Agent self-maintenance gate v216 - 0/1

Status 2026-12-20: v216 failed **0/1** in the bounded unattended session on
the same live fresh Colab T4 endpoint exposed through a Cloudflare quick
tunnel. For the `--replace-region ...:lines:27:29` selector the first model
output defined a helper function (`validate_string_or_none`) in the region
block, rejected with `ValueError: region block must contain statements, not a
full function/class`. The repair round returned only four calls to that
undefined helper; the applied bad edit (`diff_lines: 18`) made all 13 hidden
tests fail (0 passed / 13 failed), and the next repair returned the same body
rejected with `ValueError: edit produced no change`. Final hidden stayed
0 passed / 13 failed. The real reference fix is applied to the product. No
capability claim follows.

- Base commit: `3310897d` (package commit `5ddcfeb5`); `gate_loop --validate`
  reported `verdict: ok` before the run (base hidden 9 failed / 4 passed,
  reference hidden 13 passed, selector resolved `(27, 29)`, targeted
  `tests/test_teacher_notes_provenance.py` 5 passed before hidden append).
- Selector: `--replace-region
  src/atomzero/teacher_notes.py:add_teacher_note:lines:27:29` (the
  `teacher/model/topic` `str(... or ...)` coercion statements). Contract:
  `add_teacher_note` must reject non-string `teacher`, `model`, `topic`, and
  `source_url` values with `ValueError` (preserving `None`/empty-string
  defaults), while preserving valid string metadata, provenance, answer
  type/bytes handling, limits, control-character checks, and URL validation.
- Hidden tests: 13 collected tests in
  `data/cava_selfmaint_v216/hidden/test_t1.py` (9 parametrized non-string
  metadata params across teacher/model/topic/source_url asserting `ValueError`
  and no stored note, plus controls for valid metadata storage/provenance,
  None/empty defaults, answer type/bytes rules, limits/control-chars/URL).
- Model: Qwen2.5-Coder-14B-Instruct (Colab T4) over
  `https://banners-high-upper-receptor.trycloudflare.com`,
  `ATOMZERO_MODEL_TIMEOUT=120`, preflight `OK` (endpoint already warm).
- Wall time: task 157.9 s; model calls 4, edit steps 2, `diff_lines: 18`;
  errors `["ValueError: region block must contain statements, not a full
  function/class", "ValueError: edit produced no change"]`.
- Trace: baseline `4 passed, 9 failed`; plan; first model raw (425 chars)
  emitted four `validate_string_or_none(...)` calls plus a helper `def`;
  edit rejected (helper definition in region block); repair model raw (237
  chars) emitted only the four calls; repair applied but hidden became
  `0 passed, 13 failed`; second repair returned identical body rejected as
  no-change; final hidden `0 passed, 13 failed`.
- Decision: record **0/1**; task consumed.
- Product fix: the reference fix (validate raw `teacher`, `model`, `topic`,
  `source_url` values are `None` or `str` before coercion, raising
  `ValueError(f"{label} must be a string")`) is applied to
  `src/atomzero/teacher_notes.py`; the 13 hidden tests are appended to
  `tests/test_teacher_notes_provenance.py` (**18 passed**).
- Real-issue tally after v216: **104/194** (v215 104/193, v216 0/1).

Artifacts: `data/cava_selfmaint_v216/results/`.
