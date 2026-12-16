# verify_prompt reports the wrong source after repair de-duplicates answers

`verify_prompt` in `src/atomzero/verifier_pipeline.py` runs deterministic
repairs over the flattened adapter answers and then reports which source
produced the chosen answer. `repair_candidates` appends repairs and drops exact
duplicates, so the repaired list is often shorter than the original flattened
list. The source check still indexes the original `flat`/`names` lists with the
position from the repaired list, so after a duplicate is removed an unchanged
answer is mislabelled: the CLI can print `[repair#1:...]` for an answer that
came from the `hard` adapter without any modification.

Replace the selected `if chosen < len(flat) ... else:` statement so an
unchanged candidate is attributed to the adapter that produced it even after
duplicates were removed, a genuinely repaired candidate stays labelled
`repair`, and retry answers keep their `json_retry`/`<kind>_retry` labels.
