"""Minimal Hetzner Storage Box SFTP helper.

Credentials are read from Desktop/goal.txt; nothing secret is printed.
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from pathlib import Path

import paramiko

GOAL = Path(r"C:\Users\biris\Desktop\goal.txt")
HOST = "u734861.your-storagebox.de"
USER = "u734861"


def password() -> str:
    text = GOAL.read_text(encoding="utf-8", errors="replace")
    line = next(line for line in text.splitlines()
                if "storage box" in line.lower())
    match = re.search(r'password:\s*"?([^"\s]+)', line)
    if not match:
        raise SystemExit("storage box password not found in goal.txt")
    return match.group(1)


def connect():
    transport = paramiko.Transport((HOST, 22))
    transport.connect(username=USER, password=password())
    return transport, paramiko.SFTPClient.from_transport(transport)


def ensure_dir(sftp, path: str) -> None:
    parts = [part for part in path.split("/") if part]
    current = ""
    for part in parts:
        current += "/" + part
        try:
            sftp.stat(current)
        except IOError:
            sftp.mkdir(current)


def upload(sftp, source: Path, remote: str) -> None:
    if source.is_file():
        sftp.put(str(source), remote)
        print(f"uploaded {source} -> {remote}", flush=True)
        return
    ensure_dir(sftp, remote)
    for child in sorted(source.rglob("*")):
        rel = child.relative_to(source).as_posix()
        target = f"{remote}/{rel}"
        if child.is_dir():
            ensure_dir(sftp, target)
            continue
        sftp.put(str(child), target)
        print(f"uploaded {child} -> {target}", flush=True)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--upload", nargs=2, metavar=("LOCAL", "REMOTE"))
    parser.add_argument("--list", default="")
    parser.add_argument("--remove-local", action="store_true")
    args = parser.parse_args()
    transport, sftp = connect()
    try:
        if args.check:
            print("remote_root", sftp.listdir("."))
            stat = sftp.stat(".")
            print("remote_uid", stat.st_uid, "remote_gid", stat.st_gid)
        if args.list:
            print(args.list, sftp.listdir(args.list))
        if args.upload:
            source = Path(args.upload[0]).resolve()
            if not source.exists():
                raise SystemExit(f"missing local path: {source}")
            upload(sftp, source, args.upload[1])
            if args.remove_local:
                if source.is_dir():
                    shutil.rmtree(source)
                else:
                    source.unlink()
                print(f"removed local {source}", flush=True)
    finally:
        sftp.close()
        transport.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
