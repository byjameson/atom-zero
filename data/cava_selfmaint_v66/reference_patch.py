"""Reference fix for the cava_selfmaint_v66 save-failure issue."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = (
    '                    if teacher is not None:\n'
    '                        item["teacher"] = teacher_result or {}\n'
    '                    self._save()\n'
    '                    results.append(copy.deepcopy(item))\n'
    '        return results\n'
)

NEW = (
    '                    if teacher is not None:\n'
    '                        item["teacher"] = teacher_result or {}\n'
    '                    try:\n'
    '                        self._save()\n'
    '                    except Exception:\n'
    '                        self._reload()\n'
    '                        raise\n'
    '                    results.append(copy.deepcopy(item))\n'
    '        return results\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/research_queue.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: ResearchQueue.run_approved done save')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('cava_selfmaint_v66 reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
