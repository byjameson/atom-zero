# numeric_router._durations ignores pure-hour durations

In `src/atomzero/numeric_router.py`, numeric_router._durations ignores pure-hour durations ('2 hours', '1 hour', '2-hour task') because the duration regex requires a minutes component; compound '2-hour 30-minute task' is misread as 30 minutes and route_numeric gives wrong budget answers.

_durations must return every duration in minutes including pure hours, hours+minutes compounds and minutes-only forms, without splitting compounds; preserve route_numeric budget/time routing and unrelated chat handling.
