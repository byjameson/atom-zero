"""Reference fix for doctor.check_port invalid port handling.

Target: src/atomzero/doctor.py:check_port lines 202:202.
check_port catches only OSError, but socket.bind raises OverflowError for
ports outside 0..65535 and TypeError for non-integer ports. Validate the port
inside the existing try block and also catch OverflowError so the existing
handler returns a fail Check instead of leaking an exception.
"""
from __future__ import annotations

import argparse
from pathlib import Path

OLD_BLOCK = '''            sock.bind((host, port))
        except OSError as exc:
'''

NEW_BLOCK = '''            if (isinstance(port, bool) or not isinstance(port, int)
                    or not 0 <= port <= 65535):
                raise OSError(f"port must be between 0 and 65535: {port!r}")
            sock.bind((host, port))
        except (OSError, OverflowError) as exc:
'''


def apply(repo: Path) -> None:
    path = repo / "src/atomzero/doctor.py"
    text = path.read_text(encoding="utf-8-sig")
    count = text.count(OLD_BLOCK)
    if count != 1:
        raise SystemExit(
            f"anchor not unique: doctor.check_port count={count}")
    path.write_text(text.replace(OLD_BLOCK, NEW_BLOCK, 1), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    args = parser.parse_args()
    apply(Path(args.repo).resolve())
    print("doctor.check_port invalid port fix applied")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
