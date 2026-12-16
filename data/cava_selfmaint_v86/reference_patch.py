"""Reference fix for prepared tag classifier examples deep copy."""
from __future__ import annotations

import argparse
from pathlib import Path

OLD = '        self.examples = examples\n'

NEW = (
    '        from copy import deepcopy\n'
    '        self.examples = deepcopy(examples)\n'
)


def apply(repo: Path) -> None:
    path = repo / 'src/atomzero/tag_classifier.py'
    text = path.read_text(encoding='utf-8')
    if OLD not in text:
        raise SystemExit('anchor not found: TagClassifier.__init__ examples')
    path.write_text(text.replace(OLD, NEW, 1), encoding='utf-8')


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument('--repo', required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print('tag_classifier_examples_copy reference fix applied')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
