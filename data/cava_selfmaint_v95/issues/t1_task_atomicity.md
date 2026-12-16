# timeline dedup key drops page and section provenance

`extract_timeline` in `src/atomzero/timeline.py` deduplicates events with
`key = (event["source"], event["date"], event["text"])`. The module docstring
says the timeline keeps the source, title, page/section and entities for every
event, and the final sort orders events by page and section. Because page and
section are missing from the dedup key, the same dated sentence appearing on
two different pages or sections of one source collapses to the first event,
silently dropping the other provenance.

Include `event["page"]` and `event["section"]` in the dedup key so distinct
page/section placements survive while exact duplicate rows on the same
source/date/text/page/section remain deduplicated. Replace only the `key = ...`
assignment statement in `extract_timeline`.
