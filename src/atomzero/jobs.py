"""Deterministic job specs and verification receipts.

This is the second slice of the decentralized compute plan: a job is described
by a command, an image, input hashes, expected outputs and a timeout. A provider
returns a receipt with output hashes; anyone can recompute the hashes and check
the receipt against the spec.

No scheduler, no payments, no signatures yet. The goal is the verification
contract first.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path

HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
_REQUIRED_SPEC_FIELDS = ("job_id", "command", "image")
_REQUIRED_RECEIPT_FIELDS = ("job_id", "spec_digest", "provider", "status",
                            "returncode")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"),
                      allow_nan=False).encode()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _safe_relative_name(value: object) -> bool:
    """True for a non-empty POSIX-style relative path inside the workdir."""
    if not isinstance(value, str) or not value or "\x00" in value:
        return False
    if value.startswith(("/", "\\")) or "\\" in value or ":" in value:
        return False
    reserved = {
        "con", "prn", "aux", "nul",
        "com1", "com2", "com3", "com4", "com5",
        "com6", "com7", "com8", "com9",
        "lpt1", "lpt2", "lpt3", "lpt4", "lpt5",
        "lpt6", "lpt7", "lpt8", "lpt9",
    }
    for part in value.split("/"):
        if not part or part in (".", ".."):
            return False
        # Windows strips trailing dots and spaces, so ".. " aliases "..".
        if part != part.rstrip(" ."):
            return False
        stem = part.split(".", 1)[0].rstrip(" ").lower()
        if stem in reserved:
            return False
    return True


@dataclass
class JobSpec:
    job_id: str
    command: list[str]
    image: str
    inputs: dict[str, str] = field(default_factory=dict)
    outputs: list[str] = field(default_factory=list)
    timeout_s: int = 3600
    redundancy: int = 1
    env: dict[str, str] = field(default_factory=dict)

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.job_id, str) or not self.job_id.strip():
            errors.append("job_id is required")
        if not isinstance(self.command, (list, tuple)) or not self.command:
            errors.append("command is required")
        elif any(not isinstance(part, str) or not part
                 for part in self.command):
            errors.append("command entries must be non-empty strings")
        if not isinstance(self.image, str) or not self.image.strip():
            errors.append("image is required")
        if not isinstance(self.inputs, dict):
            errors.append("inputs must be an object")
        else:
            for name, value in self.inputs.items():
                if not _safe_relative_name(name):
                    errors.append(
                        f"input path must be a safe relative path: {name!r}")
                if not isinstance(value, str) or not HEX64_RE.fullmatch(value.lower()):
                    errors.append(f"input hash invalid: {name}")
        if not isinstance(self.outputs, (list, tuple)):
            errors.append("outputs must be a list")
        else:
            seen: set[str] = set()
            for name in self.outputs:
                if not _safe_relative_name(name):
                    errors.append(
                        f"output path must be a safe relative path: {name!r}")
                    continue
                if name in seen:
                    errors.append(f"duplicate output: {name}")
                seen.add(name)
        if not _is_int(self.timeout_s) or self.timeout_s <= 0:
            errors.append("timeout_s must be a positive integer")
        if not _is_int(self.redundancy) or self.redundancy < 1:
            errors.append("redundancy must be an integer >= 1")
        if not isinstance(self.env, dict):
            errors.append("env must be an object")
        else:
            for name, value in self.env.items():
                if not isinstance(name, str) or not name or "=" in name \
                        or "\x00" in name:
                    errors.append(f"invalid env name: {name!r}")
                if not isinstance(value, str) or "\x00" in value:
                    errors.append(f"env value must be a string: {name!r}")
        return errors

    def digest(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict())).hexdigest()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "JobSpec":
        if not isinstance(payload, dict):
            raise TypeError("job spec payload must be a JSON object")
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        values = {key: json.loads(json.dumps(value))
                  for key, value in payload.items() if key in allowed}
        missing = [name for name in _REQUIRED_SPEC_FIELDS
                   if name not in values]
        if missing:
            raise ValueError(
                "job spec missing required field(s): " + ", ".join(missing))
        return cls(**values)


@dataclass
class JobReceipt:
    job_id: str
    spec_digest: str
    provider: str
    status: str
    returncode: int
    outputs: dict[str, str] = field(default_factory=dict)
    started_at: str = ""
    finished_at: str = ""
    signature: str = ""

    def validate(self) -> list[str]:
        errors: list[str] = []
        if not isinstance(self.job_id, str) or not self.job_id.strip():
            errors.append("job_id is required")
        if not isinstance(self.spec_digest, str) or \
                not HEX64_RE.fullmatch(self.spec_digest.lower()):
            errors.append("spec_digest must be 64 lowercase hex chars")
        if not isinstance(self.provider, str) or not self.provider.strip():
            errors.append("provider is required")
        if not isinstance(self.status, str) or \
                self.status not in ("ok", "failed"):
            errors.append("status must be ok or failed")
        if not _is_int(self.returncode):
            errors.append("returncode must be an integer")
        elif self.status == "ok" and self.returncode != 0:
            errors.append("status ok requires returncode 0")
        if not isinstance(self.outputs, dict):
            errors.append("outputs must be an object")
        else:
            for name, value in self.outputs.items():
                if not _safe_relative_name(name):
                    errors.append(
                        f"output path must be a safe relative path: {name!r}")
                if not isinstance(value, str) or not HEX64_RE.fullmatch(value.lower()):
                    errors.append(f"output hash invalid: {name}")
        for label in ("started_at", "finished_at", "signature"):
            if not isinstance(getattr(self, label), str):
                errors.append(f"{label} must be a string")
        return errors

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "JobReceipt":
        if not isinstance(payload, dict):
            raise TypeError("job receipt payload must be a JSON object")
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        values = {key: json.loads(json.dumps(value))
                  for key, value in payload.items() if key in allowed}
        missing = [name for name in _REQUIRED_RECEIPT_FIELDS
                   if name not in values]
        if missing:
            raise ValueError(
                "job receipt missing required field(s): " + ", ".join(missing))
        return cls(**values)


def verify_receipt(spec: JobSpec, receipt: JobReceipt,
                   files: dict[str, str | Path]) -> dict:
    problems: list[str] = []
    spec_errors = spec.validate()
    problems.extend(f"spec: {error}" for error in spec_errors)
    receipt_errors = receipt.validate()
    problems.extend(f"receipt: {error}" for error in receipt_errors)
    if receipt.job_id != spec.job_id:
        problems.append("job_id mismatch")
    try:
        expected_digest = spec.digest()
    except (TypeError, ValueError) as exc:
        problems.append(f"spec digest invalid: {exc}")
    else:
        stored_digest = receipt.spec_digest \
            if isinstance(receipt.spec_digest, str) else ""
        if stored_digest.lower() != expected_digest:
            problems.append("spec digest mismatch")
    if receipt.status != "ok":
        problems.append("job status is not ok")
    output_names = spec.outputs if isinstance(spec.outputs, (list, tuple)) else []
    output_hashes = receipt.outputs if isinstance(receipt.outputs, dict) else {}
    for name in output_names:
        if not isinstance(name, str):
            # Already reported by spec.validate(); a non-string name cannot
            # be looked up in the files mapping.
            continue
        path = files.get(name)
        if path is None or not Path(path).is_file():
            problems.append(f"missing output: {name}")
            continue
        expected_hash = output_hashes.get(name)
        if not isinstance(expected_hash, str) or not expected_hash:
            problems.append(f"missing output hash: {name}")
            continue
        try:
            actual_hash = sha256_file(path)
        except OSError:
            problems.append(f"unreadable output: {name}")
            continue
        if actual_hash != expected_hash.lower():
            problems.append(f"output hash mismatch: {name}")
    declared = {name for name in output_names if isinstance(name, str)}
    for name in output_hashes:
        if name not in declared:
            problems.append(f"unexpected output: {name}")
    return {"ok": not problems, "problems": problems}


def run_job(spec: JobSpec, workdir: str | Path, *,
            provider: str = "local", env: dict[str, str] | None = None) -> JobReceipt:
    """Execute a job locally and return a receipt (no signature yet)."""
    errors = spec.validate()
    if errors:
        raise ValueError("; ".join(errors))
    if not isinstance(provider, str) or not provider.strip():
        raise ValueError("provider must be a non-empty string")
    root = Path(workdir).expanduser()
    root.mkdir(parents=True, exist_ok=True)
    for name, expected in spec.inputs.items():
        path = root / name
        if not path.is_file():
            raise FileNotFoundError(f"input missing: {name}")
        if sha256_file(path) != expected.lower():
            raise ValueError(f"input hash mismatch: {name}")
    merged_env = os.environ.copy()
    merged_env.update(spec.env)
    merged_env.update(env or {})
    before = {
        name: (sha256_file(root / name) if (root / name).is_file() else None)
        for name in spec.outputs}
    started = _now()
    result = subprocess.run(
        spec.command, cwd=root, env=merged_env, text=True,
        capture_output=True, timeout=spec.timeout_s)
    outputs = {}
    for name in spec.outputs:
        path = root / name
        if not path.is_file():
            continue
        digest = sha256_file(path)
        if before.get(name) == digest:
            # Unchanged from a previous run: not this run's result.
            continue
        outputs[name] = digest
    missing = [name for name in spec.outputs if name not in outputs]
    return JobReceipt(
        job_id=spec.job_id,
        spec_digest=spec.digest(),
        provider=provider,
        status=("ok" if result.returncode == 0 and not missing
                else "failed"),
        returncode=result.returncode,
        outputs=outputs,
        started_at=started,
        finished_at=_now(),
    )
