# format_router._one_sentence truncates replies at title abbreviations and initials

In `src/atomzero/format_router.py`, `_one_sentence` splits at the first regex sentence boundary, so replies beginning with a title abbreviation or dot-separated initials (e.g. `Dr. Smith went home. He rested.`, `J. K. Rowling wrote it.`, `The U.S. Army arrived.`) are truncated to `Dr.`/`J.`/`The U.S.` before real content.

`_one_sentence` must scan candidate boundaries and skip tokens matching common title abbreviations or dot-separated initials (case-insensitive), returning the complete first real sentence or the whole stripped text when no boundary remains, while preserving normal splitting, lowercase `e.g.`, decimals, 35-word cap, missing-final-punctuation and empty-input behavior.
