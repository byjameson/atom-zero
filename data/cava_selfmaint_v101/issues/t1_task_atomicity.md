# Citation sources keep provenance from the first hit only

`add_citation_source` in `src/atomzero/doc_memory.py` merges hits into a
source-keyed citation map. It copies provenance fields (`kind`, `source_url`,
`teacher`, `model`, `verified`, `reviewer`, `verified_at`) only inside the
`if source is None:` branch, so later hits for the same source can add pages
and sections but can never refresh verification metadata.

This is visible through the public `grounded_answer` path when a caller passes
hits whose metadata differs. For a source whose first hit has no verification
fields and whose second hit is a verified note, the returned
`answer["sources"]` row still lacks `verified`, `reviewer`, `verified_at` and
`source_url`, even though the answer text and evidence were built from the
verified hit.

In `add_citation_source`, replace only the `if source is None:` statement so
the provenance field loop runs for every hit while the source row is created
once and pages/sections keep their existing deduplicated merge. The first
title is not overwritten.
