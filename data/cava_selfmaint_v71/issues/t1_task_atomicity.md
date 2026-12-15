# promote_candidate converts aware now timestamps to UTC

When now is a timezone-aware datetime, convert it with astimezone(timezone.utc) before formatting promoted_at as %Y-%m-%dT%H:%M:%SZ. Keep naive datetimes, canonical string and None behavior unchanged. Replace only the stamp assignment statement in promote_candidate.
