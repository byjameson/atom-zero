"""Reference fix for prepared instruction_check JSON object scanning."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '''    if kind == "json_keys":
        match = JSON_RE.search(text)
        if not match:
            return False, "no_json"
        try:
            obj = json.loads(match.group(0))
        except Exception:
            return False, "bad_json"
        keys = [str(key).lower() for key in obj]
        missing = [key for key in check["keys"] if key not in keys]
        return not missing, f"missing={','.join(missing) or '-'}"
'''

NEW = r'''    if kind == "json_keys":
        decoder = json.JSONDecoder()
        best_missing = None
        for match in re.finditer(r"\{", text):
            try:
                candidate, _end = decoder.raw_decode(text[match.start():])
            except (TypeError, ValueError):
                continue
            if not isinstance(candidate, dict):
                continue
            keys = [str(key).lower() for key in candidate]
            missing = [key for key in check["keys"] if key not in keys]
            if not missing:
                return True, "missing=-"
            if best_missing is None or len(missing) < len(best_missing):
                best_missing = missing
        if best_missing is not None:
            return False, f"missing={','.join(best_missing) or '-'}"
        return False, ("bad_json" if JSON_RE.search(text) else "no_json")
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/instruction_check.py"
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        raise SystemExit(
            "anchor not found: check_reply json_keys block")
    if text.count(OLD) != 1:
        raise SystemExit(
            "anchor not unique: check_reply json_keys block")
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("instruction_check_json_object_scan reference fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
