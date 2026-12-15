# _task_recent converts aware timestamps to local time

A timezone-aware ISO timestamp must be converted with astimezone() before tzinfo is dropped, so equivalent instants compare consistently with the naive local cutoff. Replace only the parsed.replace(tzinfo=None) assignment in _task_recent; keep naive/invalid handling.
