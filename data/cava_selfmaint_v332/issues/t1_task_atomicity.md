# web_research.html_to_text leaks <title> inside SVG/noscript into page title

In `src/atomzero/web_research.py`, `_Text.handle_starttag` sets title mode on any `<title>` tag even when `_skip` is nonzero, so `<svg><title>Icon Title</title></svg>` or noscript title is appended to the page title (e.g. `('Page TitleIcon Title', 'Body')`, SVG-only title `('Icon', 'Body')`).

`_Text.handle_starttag` must ignore `<title>` while inside skipped elements (`_skip > 0`) and only capture the document title outside svg/script/style/noscript, preserving normal HTML/text handling.
