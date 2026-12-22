# chat_server.Handler.do_POST dispatches search on raw self.path

In `src/atomzero/chat_server.py`, `Handler.do_POST` allowlists the parsed `route` but branches on `self.path == "/v1/documents/search"`, so `/v1/documents/search?trace=1` falls through to the generation branch and fails on missing model.

`Handler.do_POST` must dispatch POST `/v1/documents/search` using the parsed URL path (`route`) so valid query strings still run document search, while preserving query-less search, auth, invalid-JSON and unknown-route behavior.
