"""Optional OpenAI-compatible teacher provider.

Point ``base_url`` at a local Ollama OpenAI-compatible endpoint or another
compatible server. The provider is only called by an explicit request; it is
never used automatically and its output is stored as unverified teacher data.
"""
from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "atomzero-local-assistant/0.1"
MAX_RESPONSE_BYTES = 2_000_000


class _RedirectWithoutAuth(urllib.request.HTTPRedirectHandler):
    """Follow redirects but never forward the API key to the new host."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        new = super().redirect_request(req, fp, code, msg, headers, newurl)
        if new is not None:
            new.remove_header("Authorization")
        return new


class TeacherProviderError(RuntimeError):
    pass


class TeacherProvider:
    def __init__(self, base_url: str, model: str, api_key: str = "",
                 timeout: int = 60, label: str = "openai-compatible"):
        base_url = str(base_url or "").strip()
        model = str(model or "").strip()
        if not base_url or not model:
            raise TeacherProviderError(
                "teacher base URL and model are required")
        try:
            parsed = urllib.parse.urlparse(base_url)
            hostname = parsed.hostname
            port = parsed.port
        except ValueError as exc:
            raise TeacherProviderError(
                f"teacher URL is invalid: {exc}") from exc
        if (parsed.scheme not in ("http", "https") or not hostname
                or (port is not None and not 1 <= port <= 65535)
                or any(char.isspace() or ord(char) < 32 or ord(char) == 127
                       for char in parsed.netloc)):
            raise TeacherProviderError("teacher URL must be an http(s) URL")
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = str(api_key or "")
        try:
            self.timeout = max(1, min(int(timeout), 300))
        except (TypeError, ValueError, OverflowError) as exc:
            raise TeacherProviderError(
                "teacher timeout must be an integer") from exc
        self.label = str(label or "openai-compatible")[:100]
        self.host = parsed.netloc.rsplit("@", 1)[-1]
        self.endpoint = (
            self.base_url if self.base_url.endswith("/chat/completions")
            else self.base_url + "/chat/completions")

    def ask(self, prompt: str, system: str = "",
            max_tokens: int = 512) -> str:
        prompt = str(prompt or "").strip()
        if not prompt:
            raise TeacherProviderError("prompt is required")
        try:
            max_tokens = max(1, min(int(max_tokens), 2048))
        except (TypeError, ValueError) as exc:
            raise TeacherProviderError("max_tokens must be an integer") from exc
        messages = []
        if system:
            messages.append({"role": "system", "content": str(system)})
        messages.append({"role": "user", "content": prompt})
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "max_tokens": max_tokens,
        }
        headers = {
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            self.endpoint, data=json.dumps(body).encode("utf-8"),
            headers=headers, method="POST")
        try:
            opener = urllib.request.build_opener(_RedirectWithoutAuth)
            with opener.open(request, timeout=self.timeout) as response:
                raw = response.read(MAX_RESPONSE_BYTES + 1)
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read(500).decode("utf-8", errors="replace")
            except Exception:
                detail = ""
            raise TeacherProviderError(
                f"teacher provider HTTP {exc.code}: {detail}") from exc
        except Exception as exc:
            raise TeacherProviderError(
                f"teacher provider request failed: {exc}") from exc
        if len(raw) > MAX_RESPONSE_BYTES:
            raise TeacherProviderError("teacher provider response is too large")
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise TeacherProviderError(
                "teacher provider returned invalid JSON") from exc
        try:
            content = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise TeacherProviderError(
                "teacher provider response has no message content") from exc
        if isinstance(content, list):
            content = " ".join(
                str(part.get("text", "")) for part in content
                if isinstance(part, dict))
        if not isinstance(content, str):
            raise TeacherProviderError(
                "teacher provider returned invalid message content")
        content = content.strip()
        if not content:
            raise TeacherProviderError("teacher provider returned an empty answer")
        return content
