"""Post-run provenance repair for JEPA Applied Round18 artifacts.

Bug: run_*.json ``trunk_sha256`` was copied from ``model.online_trunk_sha256``
which was computed at model build (initial random init) and never refreshed
after training.  The saved checkpoints' state_dicts are correct, and the
target arms already recorded the actual final dense-CE teacher trunk hash.

This script does NOT change any model state_dict, training recipe, metric,
gate, or frozen eval data.  It deterministically recomputes each run's final
online trunk hash from its saved checkpoint state_dict and rewrites only the
``trunk_sha256`` field in the run JSONs, preserving raw copies and writing a
complete correction manifest.
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

import torch

TMP = Path(r"C:\Users\biris\AppData\Local\Temp\opencode")
WT = TMP / "jepa_applied_round18_wt"
sys.path.insert(0, str(WT / "research"))
import jepa_applied_round18_skill_fallback as r18  # noqa: E402

ART = TMP / "jepa18_artifacts"
ART_RAW = TMP / "jepa18_artifacts_raw"
MANIFEST = TMP / "jepa18_trunk_provenance_repair.json"
POD_DIRS = {
    "a": TMP / "jepa18_artifacts_a",
    "b": TMP / "jepa18_artifacts_b",
}
ARMS = tuple(r18.ROUND18_ARMS)
SEEDS = tuple(r18.ROUND18_SEEDS)
TARGETS = tuple(r18.ROUND18_TARGET_ARMS)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def sha256_file(p: Path) -> str:
    return sha256_bytes(p.read_bytes())


def pod_for_seed(seed: int) -> str:
    return "a" if seed in range(60, 65) else "b"


def state_dict_sha256(sd: dict) -> str:
    """Full state_dict canonical hash to prove model tensors are unmodified."""
    h = hashlib.sha256()
    for k in sorted(sd):
        t = sd[k]
        if not torch.is_tensor(t):
            raise TypeError(f"non-tensor state_dict entry {k}")
        h.update(k.encode("utf-8"))
        h.update(b"\0")
        h.update(str(tuple(t.shape)).encode("utf-8"))
        h.update(b"\0")
        h.update(str(t.dtype).encode("utf-8"))
        h.update(b"\0")
        h.update(t.detach().cpu().contiguous().reshape(-1).view(torch.uint8).numpy().tobytes())
        h.update(b"\0")
    return h.hexdigest()


def target_trunk_sha256(sd: dict) -> str | None:
    pref = "target_trunk."
    sub = {k[len(pref):]: v for k, v in sd.items() if k.startswith(pref)}
    if not sub:
        return None
    return r18.trunk_state_dict_sha256(r18._trunk_subset(sub))


def main() -> int:
    if not ART_RAW.exists():
        shutil.copytree(ART, ART_RAW)
        print(f"preserved raw combined run JSON dir at {ART_RAW}")
    else:
        print(f"raw backup already exists at {ART_RAW} (not overwritten)")

    raw_files = sorted(ART_RAW.glob("run_*_s*.json"))
    if len(raw_files) != 60:
        raise SystemExit(f"expected 60 raw run JSONs, found {len(raw_files)}")

    rows = {}
    model_info = {}
    problems = []

    for seed in SEEDS:
        pod = pod_for_seed(seed)
        for arm in ARMS:
            name = f"run_{arm}_s{seed}.json"
            raw_path = ART_RAW / name
            out_path = ART / name
            if not raw_path.is_file():
                problems.append(f"missing {raw_path}")
                continue
            raw_bytes = raw_path.read_bytes()
            d = json.loads(raw_bytes.decode("utf-8"))
            if d.get("arm") != arm or int(d.get("seed", -1)) != seed:
                problems.append(f"{name}: arm/seed mismatch")
            mp = POD_DIRS[pod] / f"model_{arm}_s{seed}.pt"
            if not mp.is_file():
                problems.append(f"{name}: missing model {mp}")
                continue
            actual_file_sha = sha256_file(mp)
            if d.get("saved_model_sha256") != actual_file_sha:
                problems.append(
                    f"{name}: saved_model_sha256 {d.get('saved_model_sha256')} != file {actual_file_sha}")
            ck = torch.load(str(mp), map_location="cpu", weights_only=False)
            if not isinstance(ck, dict) or "state_dict" not in ck:
                problems.append(f"{name}: malformed checkpoint")
                continue
            sd = ck["state_dict"]
            actual_online = r18.trunk_state_dict_sha256(r18._trunk_subset(sd))
            sd_sha = state_dict_sha256(sd)
            tgt_sha = target_trunk_sha256(sd) if arm in TARGETS else None
            meta_online = str(ck.get("online_trunk_sha256", ""))
            model_info[(arm, seed)] = {
                "model_path": str(mp),
                "model_sha256": actual_file_sha,
                "state_dict_sha256": sd_sha,
                "actual_online_trunk_sha256": actual_online,
                "recorded_meta_online_trunk_sha256": meta_online,
                "actual_target_trunk_sha256": tgt_sha,
                "checkpoint_online_hash_stale": meta_online != actual_online,
            }
            rows[(arm, seed)] = {"path": out_path, "raw_path": raw_path, "data": d,
                                 "raw_sha256": sha256_bytes(raw_bytes)}

    if problems:
        print("PRE-REPAIR PROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1

    # Cross-shard teacher identity checks (ground truth from checkpoint state).
    repair_rows = []
    for (arm, seed), rec in sorted(rows.items()):
        d = rec["data"]
        raw_path = rec["raw_path"]
        out_path = rec["path"]
        old_trunk = str(d.get("trunk_sha256", ""))
        mi = model_info[(arm, seed)]
        new_trunk = mi["actual_online_trunk_sha256"]

        if arm in TARGETS:
            dense = rows[("ce_dense", seed)]["data"]
            dense_mi = model_info[("ce_dense", seed)]
            if dense_mi["actual_online_trunk_sha256"] != mi["actual_target_trunk_sha256"]:
                problems.append(
                    f"{arm} s{seed}: target checkpoint trunk {mi['actual_target_trunk_sha256']} != ce_dense actual {dense_mi['actual_online_trunk_sha256']}")
            if d.get("dense_teacher_trunk_sha256") != dense_mi["actual_online_trunk_sha256"]:
                problems.append(
                    f"{arm} s{seed}: run dense_teacher_trunk_sha256 {d.get('dense_teacher_trunk_sha256')} != ce_dense actual {dense_mi['actual_online_trunk_sha256']}")
            if d.get("target_trunk_sha256") != dense_mi["actual_online_trunk_sha256"]:
                problems.append(
                    f"{arm} s{seed}: run target_trunk_sha256 {d.get('target_trunk_sha256')} != ce_dense actual {dense_mi['actual_online_trunk_sha256']}")
            if d.get("dense_teacher_checkpoint_sha256") != dense["saved_model_sha256"]:
                problems.append(
                    f"{arm} s{seed}: dense_teacher_checkpoint_sha256 != ce_dense saved_model_sha256")
            if dense.get("trunk_sha256") != dense_mi["actual_online_trunk_sha256"] and dense.get("trunk_sha256") != old_trunk:
                # ce_dense is processed on its own; just verify raw value is the stale hash
                pass
        else:
            if d.get("dense_teacher_trunk_sha256") or d.get("target_trunk_sha256"):
                problems.append(f"{arm} s{seed}: control arm has nonempty teacher/target fields")

        # Rewrite only trunk_sha256; verify byte-level JSON equivalence otherwise.
        repaired = dict(d)
        repaired["trunk_sha256"] = new_trunk
        changed = [k for k in set(d) | set(repaired) if d.get(k) != repaired.get(k)]
        if changed != ["trunk_sha256"]:
            problems.append(f"{arm} s{seed}: unexpected changed keys {changed}")

        out_bytes = (json.dumps(repaired, indent=2, sort_keys=True) + "\n").encode("utf-8")
        # Preserve exact formatting of raw file for all non-target fields by using a
        # minimal string replacement if possible; otherwise canonical JSON.
        raw_text = raw_path.read_text(encoding="utf-8")
        old_token = json.dumps(old_trunk)
        new_token = json.dumps(new_trunk)
        count = raw_text.count(old_token)
        if count == 1:
            out_bytes = raw_text.replace(old_token, new_token, 1).encode("utf-8")
        else:
            out_bytes = (json.dumps(d, indent=2) + "\n").encode("utf-8")
            # ensure only field changed semantically
            out_obj = json.loads(out_bytes.decode("utf-8"))
            out_obj["trunk_sha256"] = new_trunk
            out_bytes = (json.dumps(out_obj, indent=2) + "\n").encode("utf-8")
        out_path.write_bytes(out_bytes)
        check = json.loads(out_path.read_text(encoding="utf-8"))
        diff = [k for k in set(d) | set(check) if d.get(k) != check.get(k)]
        if diff != ["trunk_sha256"] or check.get("trunk_sha256") != new_trunk:
            problems.append(f"{arm} s{seed}: rewrite verification failed diff={diff}")

        repair_rows.append({
            "arm": arm, "seed": seed, "pod_dir": pod_for_seed(seed),
            "raw_run_json_sha256": rec["raw_sha256"],
            "repaired_run_json_sha256": sha256_bytes(out_bytes),
            "old_trunk_sha256": old_trunk,
            "new_trunk_sha256": new_trunk,
            "changed_fields": changed,
            "saved_model_sha256": d["saved_model_sha256"],
            "actual_online_trunk_sha256": new_trunk,
            "actual_target_trunk_sha256": mi["actual_target_trunk_sha256"],
            "checkpoint_state_dict_sha256": mi["state_dict_sha256"],
            "checkpoint_meta_online_hash_was_stale": mi["checkpoint_online_hash_stale"],
        })

    if problems:
        print("REPAIR PROBLEMS:")
        for p in problems:
            print(" -", p)
        return 1

    manifest = {
        "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "round": 18,
        "reason": (
            "Run JSON trunk_sha256 recorded model.online_trunk_sha256 at build "
            "(pre-training); recomputed from unmodified saved checkpoint "
            "state_dicts. No model files, metrics, eval rows, gates or recipes "
            "changed."),
        "workspace": str(WT),
        "raw_artifacts_dir": str(ART_RAW),
        "repaired_artifacts_dir": str(ART),
        "model_dirs": {k: str(v) for k, v in POD_DIRS.items()},
        "count": len(repair_rows),
        "changed_field": "trunk_sha256",
        "raw_files": len(raw_files),
        "models_verified": len(model_info),
        "checkpoint_meta_stale_count": sum(
            1 for m in model_info.values() if m["checkpoint_online_hash_stale"]),
        "rows": repair_rows,
    }
    MANIFEST.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "ok": True, "count": len(repair_rows),
        "checkpoint_meta_stale_count": manifest["checkpoint_meta_stale_count"],
        "manifest": str(MANIFEST),
        "ce_dense_s60": [r for r in repair_rows if r["arm"] == "ce_dense" and r["seed"] == 60][0],
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
