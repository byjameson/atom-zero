# v47 reference validation

- Date: 2026-12-15
- Base: detached worktree of `8b11ccce` (the v47 pre-registration commit)
- Drafting column: `research/gate_author.py` produced a draft; it was
  **rejected** (imports a nonexistent `FeedbackItem`, wrong `add` signature,
  default store path). The model draft is kept in
  `tmp/gate_author/v47/model_draft_rejected.py` for the record.
- Hidden test: `data/cava_selfmaint_v47/hidden/test_t1.py` (human-written)
- Reference: `data/cava_selfmaint_v47/reference_patch.py` (human-written)
- Region target:
  `src/atomzero/feedback.py:FeedbackStore.add:find:self._save()`

## 1. Drafting column verification

The assembled bundle (`tmp/gate_author/v47`, human test + prereg + reference)
was checked with:

```
python research/gate_author.py --verify tmp/gate_author/v47
```

```json
{
  "gate": "v47",
  "problems": [],
  "base_commit": "fd8de11e",
  "base_passed": false,
  "reference_passed": true,
  "verdict": "ok"
}
```

## 2. Gate orchestrator deep validation (frozen package)

```
python research/gate_loop.py --gate cava_selfmaint_v47 --validate
```

Expected: `base_passed: false`, `reference_passed: true`, `verdict: ok`.

## 3. Existing product tests with the fix

`tests/test_feedback.py` + `tests/test_gate_author.py` are expected to pass;
they are re-run after the product fix.

No agent run was started for this validation.
