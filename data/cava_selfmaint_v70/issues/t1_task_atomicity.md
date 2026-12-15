# _age_days parses ISO valid_from with Z, offset and fractional seconds

Parse valid_from with ISO semantics (normalize trailing Z/z, accept offsets and fractional seconds, treat naive values as UTC) instead of strict strptime('%Y-%m-%dT%H:%M:%S'). Replace only the then = datetime.strptime(...) statement in _age_days; invalid values still return 0.0.
