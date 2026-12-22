"""Reference fix for MemoryLedger.append non-mapping content bypass.

Target: src/atomzero/memory_ledger.py:MemoryLedger.append lines 74:88.
before/after/meta are stored as-is when truthy and _contains_content only
inspects mapping keys, so passing a raw string/list/int as before/after/meta
persists arbitrary text in the "content-free" ledger and verify() still
reports ok. The fix requires these fields to be mappings (or None) before
anything is written.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = r'''        content = _contains_content(event)
        if content:
            raise MemoryLedgerError(
                f"ledger event contains content field: {content}")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.flush()
                try:
                    os.fsync(handle.fileno())
                except OSError:
                    pass
        return event
'''

NEW_BLOCK = r'''        content = _contains_content(event)
        if content:
            raise MemoryLedgerError(
                f"ledger event contains content field: {content}")
        for label, value in (("before", before), ("after", after),
                             ("meta", meta)):
            if value is not None and not isinstance(value, dict):
                raise MemoryLedgerError(
                    f"ledger event {label} must be a mapping")
        self.path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(event, ensure_ascii=False, sort_keys=True) + "\n"
        with self._lock:
            with self.path.open("a", encoding="utf-8") as handle:
                handle.write(line)
                handle.flush()
                try:
                    os.fsync(handle.fileno())
                except OSError:
                    pass
        return event
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/memory_ledger.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: MemoryLedger.append count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("MemoryLedger.append mapping validation fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
