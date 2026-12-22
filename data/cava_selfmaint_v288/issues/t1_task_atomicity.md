# web_research.index_url treats uppercase/mixed-case HTML Content-Type as plain text

In `src/atomzero/web_research.py`, `index_url` checks `if "html" in ctype:` case-sensitively; HTTP Content-Type media types are case-insensitive, so `TEXT/HTML` or `APPLICATION/XHTML+XML` responses are stored as raw markup with URL title instead of parsed HTML, and short uppercase HTML is accepted instead of raising `"page has no usable text"`.

`web_research.index_url` must lowercase (and stringify/guard) `ctype` before checking for `"html"` so case variants run `html_to_text`, preserving plain-text handling, explicit title override, lowercase HTML parsing, and returned chunk counts.
