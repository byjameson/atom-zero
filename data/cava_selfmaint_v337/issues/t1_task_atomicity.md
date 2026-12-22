# memory_extractor._first_json_array stops at prose bracketed notes

In `src/atomzero/memory_extractor.py`, _first_json_array on prose like 'Use [the schema] below:\n```json\n[{"type":"task",...}]\n```' returns None and parse_proposals returns []; same for unfenced prose '[as requested]: [...]' and multiple invalid brackets before a valid array.

_first_json_array must scan past invalid/prose bracketed fragments to find the first valid JSON array, preserving plain/fenced/trailing/inner-bracket/first-valid/fail-closed behavior.
