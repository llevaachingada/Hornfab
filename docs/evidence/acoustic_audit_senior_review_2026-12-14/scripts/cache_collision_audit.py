"""
Cache collision audit: identify historical results contaminated by missing
driver exit (exit_radius_mm, exit_angle_deg) in the mesh/solve cache key.

The cache key was: design_hash-mesh_hash-solve_hash
Two runs with the same design knobs but different driver exits shared one key.

Usage:
    .venv\Scripts\python.exe docs/evidence/acoustic_audit_senior_review_2026-12-14/scripts/cache_collision_audit.py
"""

import csv
import hashlib
import json
import os
import pathlib
import sys
from collections import defaultdict
from datetime import datetime, timezone

import yaml

RUNS_ROOT = pathlib.Path("C:/Users/hunte/Hrns/hornlab-search/runs")
OUT_DIR = pathlib.Path(
    "C:/Users/hunte/Hrns/hornlab-search/docs/evidence/acoustic_audit_senior_review_2026-12-14"
)
DOCS_EVIDENCE = pathlib.Path("C:/Users/hunte/Hrns/hornlab-search/docs/evidence")

# Today's date prefix: exit_crowex_* runs were created 2026-12-14
TODAY = "2026-12-14"
EXIT_CROWEX_DIR_PREFIX = "2026121"  # all 20261214T* dirs
EXIT_CROWEX_NAME = "exit_crowex"


def sha256_file(path):
    """Return hex sha256 of a file, or None if unreadable."""
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()
    except Exception:
        return None


def parse_driver_from_config(cfg_path):
    """Return (exit_radius_mm, exit_angle_deg) or (None, None)."""
    try:
        with open(cfg_path, encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
        brief = cfg.get("brief") or {}
        driver = brief.get("driver") or {}
        r = driver.get("exit_radius_mm")
        a = driver.get("exit_angle_deg")
        return r, a
    except Exception:
        return None, None


def run_name_from_dir(d):
    """Return the run name (last path component)."""
    return d.name


def is_exit_crowex_run(run_dir):
    """Return True if this run is one of today's exit_crowex_* test runs."""
    name = run_dir.name
    cfg = run_dir / "config.yaml"
    # Check by directory name (timestamp prefix) OR by name key in config
    if name.startswith("20261214"):
        # Also check config name contains exit_crowex
        try:
            with open(cfg, encoding="utf-8") as f:
                cfg_data = yaml.safe_load(f)
            cfg_name = cfg_data.get("name", "")
            if EXIT_CROWEX_NAME in str(cfg_name):
                return True
        except Exception:
            pass
    return False


def collect_rows_from_ndjson(ndjson_path):
    """Yield dicts with key, design_hash, mesh_hash, solve_hash, cached, created_utc."""
    rows = []
    try:
        with open(ndjson_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    d = json.loads(line)
                    if "key" in d:
                        rows.append({
                            "key": d.get("key"),
                            "design_hash": d.get("design_hash", ""),
                            "mesh_hash": d.get("mesh_hash", ""),
                            "solve_hash": d.get("solve_hash", ""),
                            "cached": bool(d.get("cached", False)),
                            "created_utc": d.get("created_utc", ""),
                        })
                except json.JSONDecodeError:
                    pass
    except Exception:
        pass
    return rows


def collect_rows_from_designs(run_dir):
    """Fallback: collect rows from designs/*/status.json."""
    rows = []
    designs_dir = run_dir / "designs"
    if not designs_dir.is_dir():
        return rows
    for design_hash_dir in designs_dir.iterdir():
        if not design_hash_dir.is_dir():
            continue
        status_path = design_hash_dir / "status.json"
        if not status_path.exists():
            continue
        try:
            with open(status_path, encoding="utf-8") as f:
                d = json.load(f)
            if "key" in d:
                # Try to get created_utc from run dir name (timestamp)
                created_utc = ""
                run_name = run_dir.name
                if len(run_name) >= 15 and run_name[:8].isdigit():
                    # e.g. 20261022T212810Z-screen-aaf58a -> 2026-10-22T21:28:10Z
                    try:
                        ts = datetime.strptime(run_name[:15], "%Y%m%dT%H%M%S")
                        created_utc = ts.strftime("%Y-%m-%dT%H:%M:%SZ")
                    except ValueError:
                        pass
                rows.append({
                    "key": d.get("key"),
                    "design_hash": design_hash_dir.name,
                    "mesh_hash": "",
                    "solve_hash": "",
                    "cached": bool(d.get("cached", False)),
                    "created_utc": created_utc,
                })
        except Exception:
            pass
    return rows


def main():
    # --- Step 1: enumerate runs with brief.driver ---
    print("Step 1: scanning runs for brief.driver ...")
    # all_rows: list of dicts with run_name, key, design_hash, mesh_hash, solve_hash,
    #           cached, created_utc, exit_radius_mm, exit_angle_deg, is_crowex
    all_rows = []
    n_configs = 0
    n_with_driver = 0
    n_runs_no_exit = 0

    cfg_files = list(RUNS_ROOT.rglob("config.yaml"))
    # Exclude verify subdirs (those are re-evaluations and have same driver)
    cfg_files = [
        c for c in cfg_files
        if "verify" not in c.parts or c.parent.name == "verify"
        # keep only top-level config.yaml in a run, not config.yaml inside sub-runs
    ]
    # Actually be more careful: only take config.yaml that is a direct child of a run dir
    # A run dir is a direct child of RUNS_ROOT
    top_level_runs = set(
        p for p in RUNS_ROOT.iterdir() if p.is_dir()
    )

    for cfg_path in cfg_files:
        # Check it's inside a top-level run (possibly in a nested run dir)
        run_dir = cfg_path.parent
        # Determine if this is a top-level run or nested
        # Accept any config.yaml, but associate with its containing directory
        n_configs += 1
        r_mm, a_deg = parse_driver_from_config(cfg_path)
        if r_mm is None and a_deg is None:
            n_runs_no_exit += 1
            continue
        n_with_driver += 1

        crowex = is_exit_crowex_run(run_dir)

        # Collect rows
        ndjson = run_dir / "search.ndjson"
        if ndjson.exists():
            rows = collect_rows_from_ndjson(ndjson)
        else:
            rows = collect_rows_from_designs(run_dir)

        for row in rows:
            row["run_name"] = run_dir.name
            row["run_path"] = str(run_dir)
            row["exit_radius_mm"] = r_mm
            row["exit_angle_deg"] = a_deg
            row["is_crowex"] = crowex
            all_rows.append(row)

    print(f"  config.yaml files scanned: {n_configs}")
    print(f"  runs with brief.driver: {n_with_driver}")
    print(f"  runs without driver: {n_runs_no_exit}")
    print(f"  total design rows collected: {len(all_rows)}")

    # --- Step 2: group by key, find collisions ---
    print("\nStep 2: grouping by cache key ...")
    key_groups = defaultdict(list)
    for row in all_rows:
        if row["key"]:
            key_groups[row["key"]].append(row)

    n_total_keys = len(key_groups)
    print(f"  distinct keys: {n_total_keys}")

    # A COLLISION is a key with >1 distinct (exit_radius, exit_angle)
    collision_keys = {}
    for key, rows in key_groups.items():
        exit_set = set(
            (r["exit_radius_mm"], r["exit_angle_deg"]) for r in rows
        )
        if len(exit_set) > 1:
            collision_keys[key] = rows

    print(f"  keys with driver-exit collisions: {len(collision_keys)}")

    # --- Step 3: identify contaminated rows ---
    print("\nStep 3: identifying contaminated rows ...")
    contaminated = []
    crowex_contaminated = []

    for key, rows in collision_keys.items():
        # Sort by created_utc (ascending); unknown/empty times go last
        def sort_key(r):
            t = r["created_utc"]
            if not t:
                return "9999"
            return t

        rows_sorted = sorted(rows, key=sort_key)

        # Find the earliest uncached producer's driver
        reference_driver = None
        reference_created = None
        for r in rows_sorted:
            if not r["cached"]:
                reference_driver = (r["exit_radius_mm"], r["exit_angle_deg"])
                reference_created = r["created_utc"]
                break

        if reference_driver is None:
            # All cached - can't determine reference; skip
            continue

        for r in rows_sorted:
            if r["cached"]:
                this_driver = (r["exit_radius_mm"], r["exit_angle_deg"])
                if this_driver != reference_driver:
                    entry = {
                        "key": key,
                        "run_name": r["run_name"],
                        "design_hash": r["design_hash"],
                        "mesh_hash": r.get("mesh_hash", ""),
                        "solve_hash": r.get("solve_hash", ""),
                        "cached": True,
                        "created_utc": r["created_utc"],
                        "exit_radius_mm": r["exit_radius_mm"],
                        "exit_angle_deg": r["exit_angle_deg"],
                        "reference_exit_radius_mm": reference_driver[0],
                        "reference_exit_angle_deg": reference_driver[1],
                        "reference_created_utc": reference_created,
                    }
                    if r["is_crowex"]:
                        crowex_contaminated.append(entry)
                    else:
                        contaminated.append(entry)

    print(f"  contaminated rows (historical, non-crowex): {len(contaminated)}")
    print(f"  contaminated rows (exit_crowex_* today): {len(crowex_contaminated)}")

    # --- Step 4: verification spot-check ---
    print("\nStep 4: spot-checking mesh.msh and response.npz sha256 ...")
    spot_checks = []
    # Try to verify up to 5 contaminated pairs
    checked = 0
    for entry in contaminated[:20]:
        key = entry["key"]
        rows = key_groups[key]
        # Find the reference (uncached) row
        ref_rows = [r for r in rows if not r["cached"]]
        cont_rows = [r for r in rows if r["cached"] and
                     (r["exit_radius_mm"], r["exit_angle_deg"]) !=
                     (entry["reference_exit_radius_mm"], entry["reference_exit_angle_deg"])]
        if not ref_rows or not cont_rows:
            continue

        ref_row = ref_rows[0]
        cont_row = cont_rows[0]

        ref_design = pathlib.Path(ref_row["run_path"]) / "designs" / ref_row["design_hash"]
        cont_design = pathlib.Path(cont_row["run_path"]) / "designs" / cont_row["design_hash"]

        ref_mesh = sha256_file(ref_design / "mesh.msh")
        ref_resp = sha256_file(ref_design / "response.npz")
        cont_mesh = sha256_file(cont_design / "mesh.msh")
        cont_resp = sha256_file(cont_design / "response.npz")

        if any(x is None for x in [ref_mesh, ref_resp, cont_mesh, cont_resp]):
            continue

        result = {
            "key": key,
            "ref_run": ref_row["run_name"],
            "cont_run": cont_row["run_name"],
            "mesh_same": ref_mesh == cont_mesh,
            "response_same": ref_resp == cont_resp,
            "ref_mesh_sha256": ref_mesh[:16],
            "cont_mesh_sha256": cont_mesh[:16],
            "ref_resp_sha256": ref_resp[:16],
            "cont_resp_sha256": cont_resp[:16],
        }
        spot_checks.append(result)
        checked += 1
        if checked >= 5:
            break

    # --- Step 5: grep docs for contaminated run names ---
    print("\nStep 5: searching docs/evidence for contaminated run IDs ...")
    contaminated_run_names = set(e["run_name"] for e in contaminated)
    contaminated_design_hashes = set(e["design_hash"] for e in contaminated)

    affected_docs = {}  # run_name -> list of md files
    for md_file in DOCS_EVIDENCE.rglob("*.md"):
        try:
            text = md_file.read_text(encoding="utf-8", errors="replace")
        except Exception:
            continue
        for run_name in contaminated_run_names:
            if run_name in text:
                if run_name not in affected_docs:
                    affected_docs[run_name] = []
                affected_docs[run_name].append(str(md_file))

    print(f"  contaminated run names found in docs: {len(affected_docs)}")

    # --- Step 6: write CSV ---
    print("\nStep 6: writing CSV ...")
    csv_path = OUT_DIR / "data" / "cache_collision_rows.csv"
    fieldnames = [
        "key", "run_name", "design_hash", "mesh_hash", "solve_hash",
        "cached", "created_utc", "exit_radius_mm", "exit_angle_deg",
        "reference_exit_radius_mm", "reference_exit_angle_deg",
        "reference_created_utc",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for entry in contaminated:
            writer.writerow({k: entry.get(k, "") for k in fieldnames})
        for entry in crowex_contaminated:
            writer.writerow({k: entry.get(k, "") for k in fieldnames})

    print(f"  wrote {len(contaminated) + len(crowex_contaminated)} rows to {csv_path}")

    # --- Summary ---
    print("\n=== SUMMARY ===")
    print(f"Total distinct cache keys checked: {n_total_keys}")
    print(f"Keys with driver-exit collisions: {len(collision_keys)}")
    print(f"Contaminated rows (historical, non-crowex): {len(contaminated)}")
    print(f"Contaminated rows (exit_crowex_* excluded): {len(crowex_contaminated)}")
    print(f"Historical runs affected: {len(set(e['run_name'] for e in contaminated))}")
    print(f"Docs referencing contaminated runs: {sum(len(v) for v in affected_docs.values())}")

    # Print spot-check results
    if spot_checks:
        print("\nSpot-check verification (mesh.msh / response.npz):")
        for sc in spot_checks:
            print(f"  key={sc['key'][:24]}")
            print(f"    ref_run={sc['ref_run']}, cont_run={sc['cont_run']}")
            print(f"    mesh same={sc['mesh_same']}, response same={sc['response_same']}")
            print(f"    ref_mesh={sc['ref_mesh_sha256']}..., ref_resp={sc['ref_resp_sha256']}...")
            print(f"    cont_mesh={sc['cont_mesh_sha256']}..., cont_resp={sc['cont_resp_sha256']}...")

    # Print affected docs
    if affected_docs:
        print("\nAffected docs/evidence/*.md files:")
        for run_name, files in sorted(affected_docs.items()):
            for f in sorted(set(files)):
                print(f"  [{run_name}] {f}")
    else:
        print("\nNo docs/evidence/*.md files reference contaminated run names.")

    return {
        "n_total_keys": n_total_keys,
        "n_collision_keys": len(collision_keys),
        "n_contaminated": len(contaminated),
        "n_crowex_contaminated": len(crowex_contaminated),
        "contaminated": contaminated,
        "crowex_contaminated": crowex_contaminated,
        "affected_docs": affected_docs,
        "spot_checks": spot_checks,
        "collision_keys": collision_keys,
        "key_groups": key_groups,
        "n_configs": n_configs,
        "n_with_driver": n_with_driver,
    }


if __name__ == "__main__":
    result = main()
