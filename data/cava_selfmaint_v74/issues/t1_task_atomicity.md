# rank_tasks orders valid_from tie-breaks by UTC instant

Sort equal-score tasks by the UTC instant of valid_from: normalize trailing Z/z, parse ISO offsets and fractional seconds, treat naive values as UTC, and tie-break equivalent instants by id. Missing or invalid valid_from values must be tolerated without raising. Replace only the scored.sort key statement in rank_tasks.
