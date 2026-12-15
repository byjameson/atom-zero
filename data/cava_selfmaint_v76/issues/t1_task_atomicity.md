# recover_stale_running parses ISO started_at timestamps

Parse started_at with ISO semantics: normalize trailing Z/z to +00:00, accept offsets and fractional seconds, convert to a POSIX timestamp (naive values keep local-time semantics, aware values use their UTC instant). Recent Z/offset/fractional running items must not be recovered; old Z and naive local items must still be recovered; invalid values keep the existing started=0.0 fallback. Replace only the started = time.mktime(time.strptime(...)) assignment in recover_stale_running.
