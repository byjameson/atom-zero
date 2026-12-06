"""Archive local artifacts to the Hetzner Storage Box and optionally delete them.

Reads the Storage Box credentials from the desktop file, uploads each path over
SFTP, verifies the remote byte size for every file, and only then removes the
local copy when ``--delete-local`` is given. No password is written to the repo
or printed.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
from pathlib import Path

import paramiko

ROOT = Path(__file__).resolve().parents[1]
CREDENTIALS = Path.home() / "Desktop" / "storage box.txt"


def credentials() -> tuple[str, str, str]:
    lines = CREDENTIALS.read_text(encoding="utf-8").splitlines()
    host = lines[0].strip()
    user = lines[1].split(":", 1)[1].strip()
    password = lines[2].split(":", 1)[1].strip().strip('"').strip("'")
    return host, user, password


def remote_join(root: str, relative: Path) -> str:
    return root.rstrip("/") + "/" + relative.as_posix()


def ensure_dir(sftp: paramiko.SFTPClient, path: str) -> None:
    parts = [part for part in path.split("/") if part]
    current = ""
    for part in parts:
        current += "/" + part
        try:
            sftp.stat(current)
        except FileNotFoundError:
            sftp.mkdir(current)


def iter_files(path: Path):
    for base, _dirs, files in os.walk(path):
        for name in files:
            local = Path(base) / name
            yield local, local.relative_to(path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("paths", nargs="+", help="files or directories to archive")
    parser.add_argument("--remote-root", required=True)
    parser.add_argument("--delete-local", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    host, user, password = credentials()
    paths = [(Path(p) if Path(p).is_absolute() else ROOT / p).resolve()
             for p in args.paths]
    for path in paths:
        if not path.exists():
            raise SystemExit(f"missing: {path}")

    if args.dry_run:
        for path in paths:
            files = list(iter_files(path)) if path.is_dir() else [(path, path.name)]
            total = sum(local.stat().st_size for local, _ in files)
            print(json.dumps({"path": str(path), "files": len(files),
                              "bytes": total}))
        return 0

    transport = paramiko.Transport((host, 22))
    transport.connect(username=user, password=password)
    sftp = paramiko.SFTPClient.from_transport(transport)
    report = []
    ok = True
    try:
        for path in paths:
            base = path.name
            files = list(iter_files(path)) if path.is_dir() else [(path, Path(base))]
            uploaded = 0
            total = 0
            for local, relative in files:
                remote = remote_join(args.remote_root, Path(base) / relative)
                ensure_dir(sftp, remote.rsplit("/", 1)[0])
                size = local.stat().st_size
                try:
                    current = sftp.stat(remote).st_size
                except FileNotFoundError:
                    current = -1
                if current != size:
                    sftp.put(str(local), remote, confirm=True)
                remote_size = sftp.stat(remote).st_size
                if remote_size != size:
                    ok = False
                    raise SystemExit(
                        f"size mismatch {local}: local {size} remote {remote_size}")
                uploaded += 1
                total += size
            report.append({"path": str(path), "files": uploaded, "bytes": total})
            print(json.dumps(report[-1]), flush=True)
    finally:
        sftp.close()
        transport.close()

    if ok and args.delete_local:
        for path in paths:
            if path.is_dir():
                shutil.rmtree(path)
            else:
                path.unlink()
        print(json.dumps({"deleted_local": [str(p) for p in paths]}))
    print(json.dumps({"ok": ok, "report": report}))
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
