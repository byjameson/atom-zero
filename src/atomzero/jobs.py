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


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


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
        if not (self.job_id or "").strip():
            errors.append("job_id is required")
        if not self.command:
            errors.append("command is required")
        if not (self.image or "").strip():
            errors.append("image is required")
        for name, value in self.inputs.items():
            if not HEX64_RE.match((value or "").lower()):
                errors.append(f"input hash invalid: {name}")
        if self.timeout_s <= 0:
            errors.append("timeout_s must be positive")
        if self.redundancy < 1:
            errors.append("redundancy must be >= 1")
        return errors

    def digest(self) -> str:
        return hashlib.sha256(_canonical(self.to_dict())).hexdigest()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "JobSpec":
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{key: value for key, value in payload.items()
                      if key in allowed})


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
        if self.status not in ("ok", "failed"):
            errors.append("status must be ok or failed")
        if not HEX64_RE.match((self.spec_digest or "").lower()):
            errors.append("spec_digest must be 64 lowercase hex chars")
        for name, value in self.outputs.items():
            if not HEX64_RE.match((value or "").lower()):
                errors.append(f"output hash invalid: {name}")
        return errors

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, payload: dict) -> "JobReceipt":
        allowed = {f.name for f in cls.__dataclass_fields__.values()}
        return cls(**{key: value for key, value in payload.items()
                      if key in allowed})


def verify_receipt(spec: JobSpec, receipt: JobReceipt,
                   files: dict[str, str | Path]) -> dict:
    problems: list[str] = []
    if spec.validate():
        problems.extend(f"spec: {error}" for error in spec.validate())
    if receipt.validate():
        problems.extend(f"receipt: {error}" for error in receipt.validate())
    if receipt.job_id != spec.job_id:
        problems.append("job_id mismatch")
    if receipt.spec_digest != spec.digest():
        problems.append("spec digest mismatch")
    if receipt.status != "ok":
        problems.append("job status is not ok")
    for name in spec.outputs:
        path = files.get(name)
        if path is None or not Path(path).is_file():
            problems.append(f"missing output: {name}")
            continue
        if sha256_file(path) != receipt.outputs.get(name):
            problems.append(f"output hash mismatch: {name}")
    return {"ok": not problems, "problems": problems}


def run_job(spec: JobSpec, workdir: str | Path, *,
            provider: str = "local", env: dict[str, str] | None = None) -> JobReceipt:
    """Execute a job locally and return a receipt (no signature yet)."""
    errors = spec.validate()
    if errors:
        raise ValueError("; ".join(errors))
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
    started = _now()
    result = subprocess.run(
        spec.command, cwd=root, env=merged_env, text=True,
        capture_output=True, timeout=spec.timeout_s)
    outputs = {name: sha256_file(root / name)
               for name in spec.outputs if (root / name).is_file()}
    return JobReceipt(
        job_id=spec.job_id,
        spec_digest=spec.digest(),
        provider=provider,
        status="ok" if result.returncode == 0 else "failed",
        returncode=result.returncode,
        outputs=outputs,
        started_at=started,
        finished_at=_now(),
    )
