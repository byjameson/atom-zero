# web_research._check_public allows CGNAT and multicast addresses

In `src/atomzero/web_research.py`, `_check_public` checks only private/loopback/link-local/reserved flags, so CGNAT `100.64.0.0/10` and IPv4/IPv6 multicast (`224.0.0.0/4`, `ff00::/8`) are allowed when `allow_private=False`; `fetch_url`/`index_url` proceed to `urlopen` for those non-public destinations.

`_check_public` must reject an address when `not ip.is_global or ip.is_multicast` in addition to the existing checks, preserving public hosts, allow_private=True, scheme/host validation and DNS failure behavior.
