"""Reference fix for explicit cancel target type in conversation memory."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_FUNCTION = '''    def _match_active(self, session_id: str, text: str,
                      types: tuple[str, ...] = ("task", "constraint")):
        words = _stems(text)
        candidates = self.db.execute(
            "SELECT * FROM records WHERE session_id=? AND valid_to IS NULL"
            " AND type IN (%s) ORDER BY valid_from DESC, rowid DESC" %
            ",".join("?" * len(types)), (session_id, *types)).fetchall()
        best = None
        best_score = 0.0
        for row in candidates:
            cw = _stems(row["key"] + " " + row["value"])
            score = len(words & cw) / max(len(words | cw), 1)
            if score > best_score:
                best, best_score = row, score
        if best_score < 0.12:
            low = text.lower()
            explicit = None
            if re.search(r"\\b(rule|constraint|policy)\\b", low):
                explicit = "constraint"
            elif re.search(r"\\btask\\b", low):
                explicit = "task"
            if explicit in types:
                for row in candidates:
                    if row["type"] == explicit:
                        return row
        return best if best_score >= 0.12 else None
'''

NEW_FUNCTION = '''    def _match_active(self, session_id: str, text: str,
                      types: tuple[str, ...] = ("task", "constraint")):
        words = _stems(text)
        candidates = self.db.execute(
            "SELECT * FROM records WHERE session_id=? AND valid_to IS NULL"
            " AND type IN (%s) ORDER BY valid_from DESC, rowid DESC" %
            ",".join("?" * len(types)), (session_id, *types)).fetchall()
        low = text.lower()
        explicit = None
        if re.search(r"\\b(rule|constraint|policy)\\b", low):
            explicit = "constraint"
        elif re.search(r"\\btask\\b", low):
            explicit = "task"
        if explicit in types:
            candidates = [row for row in candidates
                          if row["type"] == explicit]
            if not candidates:
                return None
        best = None
        best_score = 0.0
        for row in candidates:
            cw = _stems(row["key"] + " " + row["value"])
            score = len(words & cw) / max(len(words | cw), 1)
            if score > best_score:
                best, best_score = row, score
        if best_score >= 0.12:
            return best
        if explicit in types:
            return candidates[0] if candidates else None
        return None
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/conversation_memory.py"
    text = path.read_text(encoding="utf-8")
    if OLD_FUNCTION not in text:
        raise SystemExit("anchor not found: _match_active")
    if text.count(OLD_FUNCTION) != 1:
        raise SystemExit("anchor not unique: _match_active")
    path.write_text(text.replace(OLD_FUNCTION, NEW_FUNCTION, 1),
                    encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("conversation_memory_cancel_target_type reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
