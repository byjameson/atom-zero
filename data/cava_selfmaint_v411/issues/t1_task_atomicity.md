# knowledge_gaps._load oversized-int JSON ValueError

In `src/atomzero/knowledge_gaps.py`, `KnowledgeGapStore._load()` parses the index inside `except (OSError, UnicodeDecodeError, json.JSONDecodeError)`. A JSON integer literal over Python's digit limit raises plain ValueError out of the constructor/reload instead of KnowledgeGapError('cannot read knowledge gaps: ...').

Persisted index JSON whose parse raises plain ValueError (oversized integer literal) must raise `KnowledgeGapError('cannot read knowledge gaps: ...')`; valid files, missing defaults and schema checks stay unchanged.
