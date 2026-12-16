# fetch_url checks only the initial URL, not the redirect target

`fetch_url` in `src/atomzero/web_research.py` calls `_check_public(url,
allow_private)` before opening a request, which rejects loopback, private,
link-local and reserved hosts. `urllib.request.urlopen` follows HTTP redirects
by default, and `fetch_url` stores the final URL in `final` via
`response.geturl()` but never revalidates it. A public URL can therefore
redirect to `http://127.0.0.1/...`, a private LAN address or another blocked
target, and the guarded fetch still returns the redirected body. The SSRF
guard must apply to the URL that actually answered the request.

After the response is read, revalidate the final URL with
`_check_public(final, allow_private)` before the function returns. Keep the
existing initial URL check, the `MAX_BYTES` limit, UTF-8 decoding and the
`(final, text, ctype)` return shape. `allow_private=True` must keep permitting
explicit private fetches, and a redirect that ends on a public URL must still
return the page.
