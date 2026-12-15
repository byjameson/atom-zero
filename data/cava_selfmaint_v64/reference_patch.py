"""Reference fix for the cava_selfmaint_v64 save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '                    item["error"] = ""\n'
    '                    selected.append(str(item["id"]))\n'
    '            self._save()\n'
    '\n'
    '        results: list[dict] = []\n'
)

NEW = (
    '                    item["error"] = ""\n'
    '                    selected.append(str(item["id"]))\n'
    '            try:\n'
    '                self._save()\n'
    '            except Exception:\n'
    '                self._reload()\n'
    '                raise\n'
    '\n'
    '        results: list[dict] = []\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/research_queue.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: ResearchQueue.run_approved selection save')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v64 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
