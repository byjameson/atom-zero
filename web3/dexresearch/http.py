"""Small JSON HTTP helper with backoff for public research APIs."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request

RETRY_CODES = {429, 500, 502, 503, 504}


def get_json(url: str, headers: dict | None = None, timeout: float = 20.0,
             retries: int = 3, base_delay: float = 2.0):
    request = urllib.request.Request(
        url, headers={"User-Agent": "atomzero-dexresearch/0.1",
                      **(headers or {})})
    for attempt in range(retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", "replace")[:200]
            if exc.code in RETRY_CODES and attempt < retries:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise RuntimeError(f"HTTP {exc.code}: {body}") from exc
        except urllib.error.URLError:
            if attempt < retries:
                time.sleep(base_delay * (2 ** attempt))
                continue
            raise
    raise RuntimeError("HTTP retries exhausted")
