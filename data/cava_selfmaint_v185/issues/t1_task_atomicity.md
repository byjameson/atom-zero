# extract_relations scans only the first 50 chunks of a long source

`extract_relations` in `src/atomzero/relations.py` fetches source evidence
with `docs.source_evidence(source, limit=50)["data"]` and never scans later
chunks. A real source with more than 50 chunks silently loses relations that
appear after the first 50 chunks.

Keep the source-evidence fetch for late/unknown source handling, but
supplement it with matching rows from `docs.chunks(5000)` (deduped by
source/page/section/chunk) so all chunks of a long source are scanned;
unknown-source behavior and short sources must stay unchanged.
