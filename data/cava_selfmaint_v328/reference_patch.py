"""Reference fix for jobs.JobReceipt.validate trailing-newline spec digest.

Target: src/atomzero/jobs.py:JobReceipt.validate lines 168:177.
JobReceipt.validate used HEX64_RE.match(...), where HEX64_RE is
``^[0-9a-f]{64}$``. Python's ``$`` matches before a single trailing newline, so
a 64-hex spec_digest plus '\n' passed validation (the sibling JobSpec.validate
check already uses fullmatch). The fix switches this check to fullmatch while
preserving lowercase normalization (uppercase hex is still accepted).
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        if not isinstance(self.job_id, str) or not self.job_id.strip():
            errors.append("job_id is required")
        if not isinstance(self.spec_digest, str) or \
                not HEX64_RE.match(self.spec_digest.lower()):
            errors.append("spec_digest must be 64 lowercase hex chars")
        if not isinstance(self.provider, str) or not self.provider.strip():
            errors.append("provider is required")
        if not isinstance(self.status, str) or \
                self.status not in ("ok", "failed"):
            errors.append("status must be ok or failed")
'''

NEW_BLOCK = r'''        if not isinstance(self.job_id, str) or not self.job_id.strip():
            errors.append("job_id is required")
        if not isinstance(self.spec_digest, str) or \
                not HEX64_RE.fullmatch(self.spec_digest.lower()):
            errors.append("spec_digest must be 64 lowercase hex chars")
        if not isinstance(self.provider, str) or not self.provider.strip():
            errors.append("provider is required")
        if not isinstance(self.status, str) or \
                self.status not in ("ok", "failed"):
            errors.append("status must be ok or failed")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/jobs.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: JobReceipt.validate count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("jobs.JobReceipt.validate digest newline fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
