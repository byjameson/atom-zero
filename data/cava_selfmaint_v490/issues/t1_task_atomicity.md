# web_research._Text.handle_data skip leak into title

In `src/atomzero/web_research.py`, `_Text.handle_data()` appends data to the title before checking `_skip`, so text inside `script`/`style`/`noscript`/`svg` elements nested inside `<title>` leaks into the extracted title.

Data inside skipped elements (`script`/`style`/`noscript`/`svg`, case-insensitive, including nested or inside `<title>`) must be dropped before title/body accumulation; normal titles, body text, skipped body elements, `svg`-wrapped titles, inline markup inside titles and empty input stay unchanged.
