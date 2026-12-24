"""Verifiable expert-adapter manifests and a local registry.

An expert adapter is only useful if a user can answer: which base model, which
license, which data statement, which evaluation, and does the downloaded file
still match the published hash?

This is the first slice of the decentralized expert registry described in
``docs/VISION_DECENTRALIZED_AI.md``. It is deliberately local and dependency
free: no token, no network, no signature authority yet.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import shutil
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from pathlib import Path

NAME_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,79}\Z")
VERSION_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}\Z")
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")

_REQUIRED_FIELDS = ("name", "version", "base", "base_sha256",
                    "adapter_sha256", "license", "data_statement")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def _json_safe(value: object) -> bool:
    """True if ``value`` round-trips as strict, deterministic JSON."""
    if value is None or isinstance(value, (str, bool)):
        return True
    if isinstance(value, int):
        try:
            json.dumps(value, allow_nan=False)
        except (TypeError, ValueError):
            return False
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, (list, tuple)):
        return all(_json_safe(item) for item in value)
    if isinstance(value, dict):
        return all(isinstance(key, str) and _json_safe(item)
                   for key, item in value.items())
    return False


@dataclass
class ExpertManifest:
    name: str
    version: str
    base: str
    base_sha256: str
    adapter_sha256: str
    license: str
    data_statement: str
    evals: dict = field(default_factory=dict)
    hardware: dict = field(default_factory=dict)
    author: str = ""
    signature: str = ""
    created_at: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.name, str) or not NAME_RE.match(self.name):
            errors.append("name must be a lowercase slug")
        if not isinstance(self.version, str) or not self.version.strip():
            errors.append("version is required")
        elif not VERSION_RE.match(self.version):
            errors.append("version must be a safe path identifier")
        if not isinstance(self.base, str) or not self.base.strip():
            errors.append("base is required")
        for label, value in (("base_sha256", self.base_sha256),
                             ("adapter_sha256", self.adapter_sha256)):
            if not isinstance(value, str) or not HEX64_RE.fullmatch(value.lower()):
                errors.append(f"{label} must be 64 lowercase hex chars")
        if not isinstance(self.license, str) or not self.license.strip():
            errors.append("license is required")
        if not isinstance(self.data_statement, str) or not self.data_statement.strip():
            errors.append("data_statement is required")
        for label, value in (("evals", self.evals), ("hardware", self.hardware)):
            if not isinstance(value, dict) or not _json_safe(value):
                errors.append(f"{label} must be a JSON-serializable object")
        for label in ("author", "signature", "created_at"):
            if not isinstance(getattr(self, label), str):
                errors.append(f"{label} must be a string")
        if not self.created_at and not errors:
            self.created_at = datetime.now(timezone.utc).strftime(
                "%Y-%m-%dT%H:%M:%SZ")
        return errors

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "ExpertManifest":
        if not isinstance(payload, dict):
            raise TypeError("manifest payload must be a JSON object")
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        values = {key: json.loads(json.dumps(value))
                  for key, value in payload.items() if key in allowed}
        missing = [name for name in _REQUIRED_FIELDS if name not in values]
        if missing:
            raise ValueError(
                "manifest missing required field(s): " + ", ".join(missing))
        return cls(**values)

    def digest(self) -> str:
        payload = self.to_dict()
        payload.pop("signature", None)
        return hashlib.sha256(_canonical(payload)).hexdigest()


class RegistryError(ValueError):
    pass


class LocalRegistry:
    """A directory of ``<name>/<version>/manifest.json`` + adapter file."""

    def __init__(self, root: str | Path):
        self.root = Path(root).expanduser()
        self.root.mkdir(parents=True, exist_ok=True)

    def _dir(self, name: str, version: str) -> Path:
        # Names and versions become path segments; reject anything that could
        # escape the registry root (``..``, separators, drive paths, ...).
        if not isinstance(name, str) or not NAME_RE.match(name):
            raise RegistryError(f"invalid expert name: {name!r}")
        if not isinstance(version, str) or not VERSION_RE.match(version):
            raise RegistryError(f"invalid expert version: {version!r}")
        return self.root / name / version

    def publish(self, manifest: ExpertManifest, adapter_path: str | Path,
                *, overwrite: bool = False) -> Path:
        errors = manifest.validate()
        if errors:
            raise RegistryError("; ".join(errors))
        adapter = Path(adapter_path)
        if not adapter.is_file():
            raise RegistryError(f"adapter not found: {adapter}")
        actual = sha256_file(adapter)
        if actual != manifest.adapter_sha256.lower():
            raise RegistryError(
                f"adapter hash mismatch: {actual} != {manifest.adapter_sha256}")
        target = self._dir(manifest.name, manifest.version)
        if target.exists() and not overwrite:
            raise RegistryError(f"already published: {manifest.name}/{manifest.version}")
        try:
            if target.exists():
                shutil.rmtree(target)
            target.mkdir(parents=True, exist_ok=True)
            shutil.copy2(adapter, target / "adapter.safetensors")
            (target / "manifest.json").write_text(
                json.dumps(manifest.to_dict(), indent=2, sort_keys=True) + "\n",
                encoding="utf-8")
            (target / "manifest.sha256").write_text(
                manifest.digest() + "\n", encoding="utf-8")
        except OSError as exc:
            raise RegistryError(
                f"cannot publish {manifest.name}/{manifest.version}: {exc}"
            ) from exc
        return target

    def list(self) -> list[dict]:
        rows = []
        for path in sorted(self.root.glob("*/*/manifest.json")):
            row = {"name": path.parent.parent.name,
                   "version": path.parent.name,
                   "license": None,
                   "path": str(path.parent)}
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(payload, dict):
                    raise ValueError("manifest must be a JSON object")
            except (OSError, UnicodeDecodeError, json.JSONDecodeError,
                    ValueError, RecursionError):
                row["error"] = "malformed manifest"
                rows.append(row)
                continue
            row["name"] = payload.get("name") or row["name"]
            row["version"] = payload.get("version") or row["version"]
            row["license"] = payload.get("license")
            rows.append(row)
        return rows

    def get(self, name: str, version: str) -> ExpertManifest:
        path = self._dir(name, version) / "manifest.json"
        if not path.is_file():
            raise RegistryError(f"manifest not found: {name}/{version}")
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, ValueError) as exc:
            raise RegistryError(
                f"invalid manifest: {name}/{version}: {exc}") from exc
        try:
            return ExpertManifest.from_dict(payload)
        except (TypeError, ValueError) as exc:
            raise RegistryError(
                f"invalid manifest: {name}/{version}: {exc}") from exc

    def verify(self, name: str, version: str) -> dict:
        directory = self._dir(name, version)
        manifest = self.get(name, version)
        adapter = directory / "adapter.safetensors"
        problems = []
        if manifest.name != name:
            problems.append("manifest name mismatch")
        if manifest.version != version:
            problems.append("manifest version mismatch")
        # Compute the digest before validate() fills in a missing timestamp.
        try:
            expected_digest = manifest.digest()
        except (TypeError, ValueError) as exc:
            problems.append(f"manifest digest invalid: {exc}")
            expected_digest = None
        problems.extend(f"manifest: {error}" for error in manifest.validate())
        if not adapter.is_file():
            problems.append("adapter.safetensors missing")
        else:
            try:
                actual = sha256_file(adapter)
            except OSError:
                problems.append("adapter unreadable")
            else:
                expected_adapter = manifest.adapter_sha256
                if not isinstance(expected_adapter, str) or \
                        actual != expected_adapter.lower():
                    problems.append("adapter hash mismatch")
        digest_path = directory / "manifest.sha256"
        if not digest_path.is_file():
            problems.append("manifest.sha256 missing")
        else:
            try:
                stored_digest = digest_path.read_text(
                    encoding="utf-8").strip()
            except (OSError, UnicodeDecodeError):
                problems.append("manifest.sha256 unreadable")
            else:
                if expected_digest is not None and stored_digest != expected_digest:
                    problems.append("manifest digest mismatch")
        return {"name": name, "version": version,
                "ok": not problems, "problems": problems}
