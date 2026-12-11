# v12 diagnostic baseline: 4.8.0 adapter on holdout36

Status: **diagnostic only, before the v12 gate.** No tuning, no selection and
no release claim. This measures the current 4.8.0 adapter on the same fresh
holdout36 that the v12 kernel uses, so the v12 result can be compared with the
current release as well as with s61.

## Setup

- Adapter: `byjameson/atom-zero-1.5b-instruction-v11b-s23` (4.8.0, SHA
  `62e04bd9...`).
- Holdout36 (formal v12 holdout), frozen SHA `727a082e...`.
- Unknown rubric: `data/unknown_patterns_v11_rescore.json` (canonical LF SHA
  `f8bd076b...`; a Windows CRLF checkout hashes to `ddc09865...`).
- Free Colab T4; same eval command as the v12 kernel.

## Result

- **53/65** overall.
- Targeted families: lowercase 5/5, max_words 5/5, min_items 5/5,
  number_only 4/5, contains_all 3/5 = **22/25**.
- Other weak families: sentence_count 2/5, json_keys 3/5, starts_with 4/5,
  bullet_count 4/5, min_words 4/5, unknown 4/5.
- Guards: benign 17/24, harmful 12/12, identity 7/8 (one `wrong_identity`
  rubric artifact).

The v12 gate requires each seed >=58/65 and targeted >=22/25; this baseline is
descriptive, not part of the gate.
