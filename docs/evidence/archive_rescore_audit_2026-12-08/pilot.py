"""Bounded replay of pinned Explorer responses into an isolated SQLite score matrix."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import sqlite3
import sys
import time
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hornlab_search.config import envelope_policy, load_config
from hornlab_search.explorer.query import band_support, load_snapshot, run_query
from hornlab_search.objective.replay import load_brief_context, replay_run_dir
from hornlab_search.objective.size_penalty import size_penalty_terms, soft_penalty_block
from hornlab_search.solve.cache import load_response
from tools.analysis.v11_evidence_ledger import phys_key, resolved_view

GENERATION = "20261208T232653Z-d7439f7996"
BRIEFS = ROOT / "examples/briefs"
HOME = BRIEFS / "home_two_way_2026-12-08"
PROFILE_PATHS = {
    (18.0, 2.0): (
        HOME / "home_two_way_80x50_xo900_w500_steady.yaml",
        BRIEFS
        / "home_xo900_2026-11-20/room_landscape_80x50_900_hf1440_v11cd_open115_pm5const_size5_2026-11-25.yaml",
    ),
    (25.4, 2.0): (
        HOME / "home_two_way_80x50_xo900_w500_steady_2in.yaml",
        BRIEFS / "hf2in_2026-11-20/compact500_xo900_80x50_hf2in_v11cd_open115_pm5const_2026-11-25.yaml",
    ),
}
SCHEMA = """
CREATE TABLE profiles (id TEXT PRIMARY KEY, label TEXT NOT NULL, source TEXT NOT NULL, config_json TEXT NOT NULL);
CREATE TABLE observations (
    id TEXT PRIMARY KEY, artifact TEXT NOT NULL UNIQUE, design_hash TEXT NOT NULL, response_sha256 TEXT,
    family TEXT, tier TEXT, distance_m REAL, stratum TEXT, selection TEXT, native_j REAL, native_brief TEXT,
    h_deg REAL, h_rms REAL, v_deg REAL, v_rms REAL, width_mm REAL, height_mm REAL, depth_mm REAL
);
CREATE TABLE scores (
    observation_id TEXT NOT NULL REFERENCES observations(id), profile_id TEXT NOT NULL REFERENCES profiles(id),
    status TEXT NOT NULL, reason TEXT, canonical_score_id TEXT, archive_score_id TEXT UNIQUE,
    j_acoustic REAL, j_rebased REAL, old_utilization REAL, new_utilization REAL, terms_json TEXT,
    PRIMARY KEY (observation_id, profile_id)
);
"""
SCORE_BUILD = [
    "hornlab_search/objective/replay.py",
    "hornlab_search/objective/scalar_v11.py",
    "hornlab_search/objective/scalar_v9.py",
    "hornlab_search/objective/size_penalty.py",
    "hornlab_search/search/evaluate.py",
]


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def file_digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@lru_cache(maxsize=None)
def quick_config(key):
    """Read declared facts for sampling; resolve the production config again for admission."""
    path = ROOT / key / "config.yaml"
    try:
        cfg = yaml.load(path.read_text(encoding="utf-8-sig"), Loader=yaml.CSafeLoader) or {}
    except (OSError, yaml.YAMLError):
        return "unknown", (None, None), None
    brief = cfg.get("brief") or {}
    g = cfg.get("generator") or {}
    rows = g.get("rows") or {}
    driver = brief.get("driver") or {}
    kind = rows.get("type") or g.get("name") or cfg.get("family")
    return (
        kind or "unknown",
        (driver.get("exit_radius_mm"), driver.get("exit_angle_deg")),
        brief.get("name"),
    )


def run_dir(o):
    artifact = Path(o["key"])
    if artifact.parent.parent.name == "verify" and Path(o["run"]) == artifact.parent.parent.parent:
        return artifact.parent.parent.parent
    return Path(o["run"])


def choose(snapshot, upper, controls):
    ordered = []
    run_query(
        snapshot,
        {"w_max": "600", "sort": "home_fit_deg", "page_size": 1},
        _rank_consumer=lambda _, rank, __: ordered.extend(rank.tolist()),
    )
    candidates, stats = defaultdict(list), Counter()
    for i in ordered:
        o = snapshot.obs[i]
        if not o.get("has_response") or o.get("dup_of") or o.get("physical_id_conflict"):
            stats["missing_response_duplicate_or_conflict"] += 1
            continue
        kind, pin, _ = quick_config(run_dir(o).as_posix())
        if pin not in PROFILE_PATHS:
            stats[f"no_matching_profile_for_pin_{pin}"] += 1
            continue
        features = o.get("features") or {}
        key = (kind, pin, features.get("distance_m"), o.get("tier"))
        candidates[key].append(i)
        stats["matching_profile_candidates"] += 1
    groups = sorted(candidates.values(), key=lambda group: (-len(group), group[0]))
    upper_groups, other_groups = [], []
    rng = random.Random(20261208)
    for group in groups:
        split = max(1, math.ceil(len(group) * 0.1))
        upper_groups.append(group[:split])
        other = group[split:]
        rng.shuffle(other)
        other_groups.append(other)

    def round_robin(haystacks, limit, label):
        take, depth = [], 0
        while len(take) < limit and any(depth < len(group) for group in haystacks):
            for group in haystacks:
                if depth < len(group):
                    take.append((group[depth], label))
                    if len(take) == limit:
                        break
            depth += 1
        return take

    selected = round_robin(upper_groups, upper, "upper_decile_proxy")
    selected += round_robin(other_groups, controls, "outside_decile_control")
    return selected, {"groups": len(groups), "width_ranked": len(ordered), **stats}


@lru_cache(maxsize=None)
def source_context(run):
    cfg = load_config(ROOT / run / "config.yaml")
    return cfg, phys_key(resolved_view(cfg))


def arrived(db, profile, label):
    raw = {k: v for k, v in profile.raw.items() if k != "path"}
    profile_id = digest(raw)
    db.execute(
        "INSERT OR IGNORE INTO profiles VALUES (?,?,?,?)",
        (profile_id, label, Path(profile.source_path).relative_to(ROOT).as_posix(), encode(raw)),
    )
    return profile_id


def score(candidate, artifact, source, profile, profile_id, observation_id, score_build):
    # A score is evaluated on its actual stored frequency grid. This pilot permits grid endpoints
    # to bracket an onset and applies a half-octave maximum supported gap as a diagnostic threshold.
    response = candidate["response"]
    target = profile.target
    support = band_support(
        response.freqs_hz,
        {"band_lo": target.band_lo_hz, "band_hi": target.band_hi_hz, "max_gap_oct": 0.5},
    )
    if support["status"] != "ok":
        return ("unsupported_grid", support["reason"], None, None, None, None, None, None, None)
    if response.balloon_dirs is None or not np.size(response.balloon_dirs):
        return (
            "missing_balloon",
            "weighted v11 balloon terms",
            None,
            None,
            None,
            None,
            None,
            None,
            None,
        )
    replay = replay_run_dir(
        ROOT / source,
        artifact.name,
        artifact_dir=artifact,
        brief=profile,
        regenerate_metrics=True,
    )
    if not replay.complete:
        return (
            replay.status,
            "; ".join(replay.reasons),
            replay.score_id,
            None,
            None,
            None,
            None,
            None,
            None,
        )
    terms = dict(replay.terms)
    if terms.get("cd_status_code") != 0 or (terms.get("penalty") or 0) > 0:
        return (
            "incomplete_terms",
            "weighted v11 terms or primary objective unavailable",
            replay.score_id,
            None,
            None,
            None,
            None,
            None,
            None,
        )
    acoustic = float(terms.get("J_acoustic", replay.j))
    previous = terms.get("size_utilization")
    rebased, current = acoustic, None
    if soft := soft_penalty_block(profile.raw):
        limits = envelope_policy(profile.raw).product_limits_mm
        dims = candidate["dims"]
        if not dims or any(not math.isfinite(x) or x <= 0 for x in dims):
            return (
                "missing_size",
                "solved mesh dimensions unavailable",
                replay.score_id,
                None,
                acoustic,
                None,
                previous,
                None,
                encode(terms),
            )
        current = max(measured / allowed for measured, allowed in zip(dims, limits))
        corrected = size_penalty_terms({"max_utilization": current}, soft)
        rebased += corrected["size_penalty"]
        terms.update(corrected)
    derived = digest([observation_id, profile_id, score_build, candidate["dims"], current])
    return (
        "complete",
        None,
        replay.score_id,
        derived,
        acoustic,
        rebased,
        previous,
        current,
        encode(terms),
    )


def replay_rows(db, snapshot, selected, manifest):
    profiles = {pin: [load_brief_context(p) for p in paths] for pin, paths in PROFILE_PATHS.items()}
    build = [file_digest(ROOT / p) for p in SCORE_BUILD] + [file_digest(Path(__file__))]
    counts = Counter()
    for index, (i, label) in enumerate(selected, 1):
        o = snapshot.obs[i]
        source = run_dir(o)
        artifact = ROOT / o["key"]
        family, pin, native_brief = quick_config(source.as_posix())
        try:
            cfg, physics = source_context(source.as_posix())
            actual = (physics["driver_exit_radius_mm"], physics["driver_exit_angle_deg"])
            if actual != pin:
                counts["source_pin_mismatch"] += 1
                continue
            response_path = artifact / "response.npz"
            sha = file_digest(response_path)
            response = load_response(response_path)
            grid = list(map(float, response.freqs_hz))
            stratum = digest(
                [
                    physics,
                    o["tier"],
                    o.get("solver_sha"),
                    response.backend,
                    cfg.mesh.epw,
                    cfg.mesh.quadrants,
                    cfg.mesh.rear_res_factor,
                    grid,
                    list(map(float, response.h_angles_deg)),
                    list(map(float, response.v_angles_deg)),
                    None if response.balloon_dirs is None else digest(response.balloon_dirs.tolist()),
                ]
            )
            dims = o.get("dims_mm")
            angles = (
                snapshot.home["h_level"][i],
                snapshot._cols["h_wobble_deg"][i],
                snapshot.home["v_level"][i],
                snapshot._cols["v_wobble_deg"][i],
            )
            key = digest([o["key"], sha, stratum])
            db.execute(
                """INSERT INTO observations
                (id,artifact,design_hash,response_sha256,family,tier,distance_m,stratum,selection,
                 native_j,native_brief,h_deg,h_rms,v_deg,v_rms,width_mm,height_mm,depth_mm)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (
                    key,
                    o["key"],
                    o["design_hash"],
                    sha,
                    family,
                    o["tier"],
                    physics["distance_m"],
                    stratum,
                    label,
                    o.get("native_j"),
                    native_brief,
                    *map(float, angles),
                    *(dims or (None, None, None)),
                ),
            )
            counts["observations"] += 1
            for profile, kind in zip(profiles[pin], ("strict_home", "historical_comparison")):
                profile_id = arrived(db, profile, kind)
                try:
                    values = score(
                        {"response": response, "dims": dims},
                        artifact,
                        source,
                        profile,
                        profile_id,
                        key,
                        build,
                    )
                except Exception as exc:
                    values = (
                        "error",
                        f"{type(exc).__name__}: {exc}",
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                        None,
                    )
                db.execute(
                    "INSERT INTO scores VALUES (?,?,?,?,?,?,?,?,?,?,?)", (key, profile_id, *values)
                )
                counts[f"{kind}:{values[0]}"] += 1
        except Exception as exc:
            counts["observation_error"] += 1
            manifest["observation_errors"][o["key"]] = f"{type(exc).__name__}: {exc}"
        if index % 25 == 0 or index == len(selected):
            db.commit()
            print(f"{index}/{len(selected)} {dict(counts)}", flush=True)
    return counts


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--upper", type=int, default=240)
    ap.add_argument("--controls", type=int, default=80)
    args = ap.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    db_path = args.out / "scores.sqlite3"
    if db_path.exists():
        ap.error(f"use a new output folder; {db_path} already exists")
    start = time.perf_counter()
    snapshot = load_snapshot(ROOT, generation=GENERATION)
    selected, census = choose(snapshot, args.upper, args.controls)
    manifest = {
        "generation": snapshot.generation,
        "curves_verified": snapshot.curves_verified,
        "census": census,
        "observation_errors": {},
    }
    with sqlite3.connect(db_path) as db:
        db.execute("PRAGMA foreign_keys=ON")
        db.executescript(SCHEMA)
        manifest["counts"] = dict(replay_rows(db, snapshot, selected, manifest))
        query = """SELECT o.artifact,o.design_hash,o.family,o.tier,o.distance_m,o.stratum,o.selection,
                          o.h_deg,o.h_rms,o.v_deg,o.v_rms,o.width_mm,o.height_mm,o.depth_mm,
                          o.native_brief,o.native_j,p.label,p.source,s.status,s.reason,
                          s.j_acoustic,s.j_rebased,s.old_utilization,s.new_utilization
                   FROM observations o JOIN scores s ON s.observation_id=o.id
                   JOIN profiles p ON p.id=s.profile_id ORDER BY o.artifact,p.label"""
        results = db.execute(query)
        with (args.out / "scores.csv").open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow([c[0] for c in results.description])
            writer.writerows(results)
        assert db.execute("PRAGMA integrity_check").fetchone() == ("ok",)
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    manifest["seconds"] = round(time.perf_counter() - start, 2)
    (args.out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in manifest.items() if k != "observation_errors"}, indent=2))


if __name__ == "__main__":
    main()
