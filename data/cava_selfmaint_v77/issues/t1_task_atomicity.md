# _resolve_now converts ISO now strings to local calendar date

In the ISO string branch, convert the parsed datetime with astimezone() before taking .date() so offset/Z/fractional strings resolve to the host-local calendar date. Date-only, naive datetime strings and invalid-string ValueError behavior stay unchanged. Replace only the return datetime.fromisoformat(candidate).date() line in _resolve_now.
