# TeacherProvider malformed URLs leak ValueError or are accepted

In `src/atomzero/teacher_provider.py`, `TeacherProvider('http://[::1', 'm')` leaks `ValueError: Invalid IPv6 URL` instead of `TeacherProviderError`, while `http://example.com:abc/v1`, `:70000`, `:0`, whitespace host and credential+bad-port URLs are accepted.

`TeacherProvider.__init__` must parse `urlparse(base_url)`, access `hostname`/`port` inside `try/except ValueError` raising `TeacherProviderError`, reject ports outside 1..65535 and whitespace/control characters in netloc, keeping scheme/host and other validations.
