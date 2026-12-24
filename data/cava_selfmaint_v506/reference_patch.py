"""Reference patch v506: tool_registry validates provenance type."""
from pathlib import Path
import sys

TARGET = Path("src/atomzero/tool_registry.py")
OLD = """    raw_version = data.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int):
        raise ToolRegistryError(f"{path.name}: version must be an integer")
"""
NEW = """    raw_version = data.get("version", 1)
    if isinstance(raw_version, bool) or not isinstance(raw_version, int):
        raise ToolRegistryError(f"{path.name}: version must be an integer")
    raw_provenance = data.get("provenance")
    if raw_provenance is not None and not isinstance(raw_provenance, dict):
        raise ToolRegistryError(f"{path.name}: provenance must be an object")
"""


def main(repo):
    path = Path(repo) / TARGET
    text = path.read_text(encoding="utf-8")
    if OLD not in text:
        print("reference patch 3: OLD block not found in", path)
        return 1
    path.write_text(text.replace(OLD, NEW, 1), encoding="utf-8")
    print("reference patch 3: applied", path)
    return 0


if __name__ == "__main__":
    argv = sys.argv[1:]
    if "--repo" in argv:
        repo = argv[argv.index("--repo") + 1]
    else:
        repo = argv[0] if argv and not argv[0].startswith("-") else "."
    sys.exit(main(repo))
