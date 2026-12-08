"""Delete stale Atom Zero GPU instances before they become orphan charges.

Primary protection is the on-instance job_runner (upload -> verify -> self
delete). This is the external safety net for a crashed runner or a lost SSH
session.

Dry-run by default:
    python scripts/reap_instances.py
Apply:
    python scripts/reap_instances.py --apply --max-age-hours 6

Nebius uses the Python SDK and the service-account key. Vast uses the `vastai`
CLI (already configured on this workstation). AWS is not launched yet; the
quota request is still pending.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

NEBIUS_SA = "serviceaccount-e00b56epjm1tyad9j3"
NEBIUS_KEY = "publickey-e00hftr10qtsba3f8x"
NEBIUS_PROJECT = "project-e00axqjzpr00qg9nqkqawy"
NEBIUS_PRIVATE = Path.home() / ".nebius" / "private.pem"
SSH_USER = "ubuntu"


def _age_hours(created_epoch: float | None) -> float | None:
    if not created_epoch:
        return None
    return (time.time() - float(created_epoch)) / 3600.0


def select_stale(rows: list[dict], max_age_hours: float, prefix: str,
                 now: float | None = None) -> list[dict]:
    """Return only instances that are Atom Zero, aged, and safe to delete."""
    now = time.time() if now is None else now
    stale = []
    for row in rows:
        created = row.get("created_epoch")
        if not created or not str(row.get("name", "")).startswith(prefix):
            continue
        if (now - float(created)) / 3600.0 >= max_age_hours:
            stale.append(row)
    return stale


def _nebius_instances() -> list[dict]:
    import nebius.sdk as sdk
    from nebius.api.nebius.compute.v1 import (
        InstanceServiceClient,
        ListInstancesRequest,
    )

    async def collect() -> list[dict]:
        async with sdk.SDK(
            service_account_id=NEBIUS_SA,
            service_account_public_key_id=NEBIUS_KEY,
            service_account_private_key_file_name=str(NEBIUS_PRIVATE),
            parent_id=NEBIUS_PROJECT,
        ) as client:
            service = InstanceServiceClient(client)
            response = await service.list(
                ListInstancesRequest(parent_id=NEBIUS_PROJECT))
            rows = []
            for item in response.items:
                created = getattr(item.metadata, "created_at", None)
                epoch = getattr(created, "seconds", None) if created else None
                rows.append({
                    "provider": "nebius",
                    "id": item.metadata.id,
                    "name": item.metadata.name,
                    "state": str(item.status.state),
                    "created_epoch": epoch,
                })
            return rows

    return asyncio.run(collect())


def _nebius_delete(instance_id: str) -> None:
    import nebius.sdk as sdk
    from nebius.api.nebius.compute.v1 import (
        DeleteInstanceRequest,
        InstanceServiceClient,
    )

    async def delete() -> None:
        async with sdk.SDK(
            service_account_id=NEBIUS_SA,
            service_account_public_key_id=NEBIUS_KEY,
            service_account_private_key_file_name=str(NEBIUS_PRIVATE),
            parent_id=NEBIUS_PROJECT,
        ) as client:
            service = InstanceServiceClient(client)
            op = await service.delete(DeleteInstanceRequest(id=instance_id))
            await op.wait()

    asyncio.run(delete())


def _vast_instances() -> list[dict]:
    result = subprocess.run(
        ["vastai", "show", "instances", "--raw"],
        text=True, capture_output=True)
    if result.returncode != 0:
        print("vastai list failed:", result.stderr.strip()[:200], file=sys.stderr)
        return []
    try:
        data = json.loads(result.stdout or "[]")
    except json.JSONDecodeError:
        print("vastai returned non-JSON", file=sys.stderr)
        return []
    rows = []
    for item in data:
        start = item.get("start_date") or item.get("created_at")
        label = item.get("label") or item.get("name") or ""
        rows.append({
            "provider": "vast",
            "id": str(item.get("id")),
            "name": label,
            "state": item.get("actual_status", "unknown"),
            "created_epoch": start,
        })
    return rows


def _vast_delete(instance_id: str) -> None:
    subprocess.run(["vastai", "destroy", "instance", instance_id], check=True)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true",
                        help="actually delete; default is dry-run")
    parser.add_argument("--max-age-hours", type=float, default=6.0)
    parser.add_argument("--prefix", default="atom-zero")
    args = parser.parse_args()

    rows = []
    try:
        rows += _nebius_instances()
    except Exception as exc:  # noqa: BLE001 - report and continue with Vast
        print(f"nebius list failed: {type(exc).__name__}: {exc}", file=sys.stderr)
    rows += _vast_instances()

    if not rows:
        print("INSTANCES 0")
        return 0

    stale_ids = {row["id"] for row in select_stale(
        rows, args.max_age_hours, args.prefix)}
    deleted = 0
    for row in rows:
        age = _age_hours(row.get("created_epoch"))
        stale = row["id"] in stale_ids
        age_text = "unknown" if age is None else f"{age:.1f}h"
        print(f"{row['provider']} {row['id']} {row['name']} "
              f"state={row['state']} age={age_text} stale={stale}")
        if stale and args.apply:
            try:
                if row["provider"] == "nebius":
                    _nebius_delete(row["id"])
                else:
                    _vast_delete(row["id"])
                deleted += 1
                print(f"DELETED {row['provider']} {row['id']}")
            except Exception as exc:  # noqa: BLE001
                print(f"DELETE FAILED {row['provider']} {row['id']}: "
                      f"{type(exc).__name__}: {exc}", file=sys.stderr)

    print(f"summary: instances={len(rows)} deleted={deleted} "
          f"apply={args.apply} max_age_hours={args.max_age_hours}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
