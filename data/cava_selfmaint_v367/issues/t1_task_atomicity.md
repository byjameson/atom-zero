# teacher_notes.add_teacher_note malformed source_url authority

In `src/atomzero/teacher_notes.py`, source_url with malformed ports (non-numeric, negative, >65535) or whitespace in authority is accepted and stored instead of ValueError.

Evaluate parsed.port inside try/except ValueError and reject whitespace in parsed.netloc, raising ValueError('source_url must be an http(s) URL'), preserving valid http(s) URLs and empty source_url.
