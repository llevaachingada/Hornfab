"""Audit runs from 2026-11-20 onward, without modifying run data.

Run: .venv/Scripts/python.exe docs/evidence/reseed_2026-12-08/audit_runs.py
Best means lowest Explorer home_fit_deg among valid *recorded* evaluations; it is
not historical J, a cross-objective ranking, or manufacturing fit. Coarse grids
cannot reveal between-sample wobble. Counts are evaluation records, not unique solves.
"""

import csv, json, os, re, sys
from collections import Counter
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from hornlab_search.explorer.archive import _dims
from hornlab_search.explorer.query import HOME_PLANES, HOME_TOP_HZ

OUT = Path(__file__).with_name("audit.csv")


def home(m):
    try:
        f = np.asarray(m["freqs_hz"], float)
        if f.size == 0 or not np.all(np.isfinite(f)) or f.min() > 900 or f.max() < 7500:
            return None
        result = []
        fit = 0.0
        for ax, low, lo, hi in HOME_PLANES:
            use = (f >= low) & (f <= HOME_TOP_HZ)
            if use.sum() < 5:
                return None
            a = np.asarray(m["bw_" + ax + "_deg"], float)
            if len(a) != len(f):
                return None
            x = np.log2(f[use])
            w = np.zeros(len(x))
            diff = np.diff(x)
            if np.any(diff <= 0):
                return None
            w[:-1] += diff / 2
            w[1:] += diff / 2
            w /= w.sum()
            level = a[use] @ w
            wobble = np.sqrt(((a[use] - level) ** 2) @ w)
            if not np.isfinite(level + wobble):
                return None
            result.extend((float(level), float(wobble)))
            fit += wobble + max(0, lo - level) + max(0, level - hi)
        return float(fit), result
    except (KeyError, TypeError, ValueError, IndexError, ZeroDivisionError):
        return None


def compact(v):
    return json.dumps(v, sort_keys=True, separators=(",", ":")) if v is not None else ""


def main():
    rows = []
    runs_root = ROOT / "runs"
    pattern = re.compile(r"^2026(?:11(?:2\d|30)|12\d\d)T")
    dirs = {d for d in runs_root.iterdir() if d.is_dir() and pattern.match(d.name)}
    for base, subdirs, files in os.walk(runs_root):
        subdirs[:] = [s for s in subdirs if s != "designs"]
        d = Path(base)
        if "search.ndjson" not in files:
            continue
        if pattern.match(d.name):
            dirs.add(d)
            continue
        if "run.json" not in files or re.match(r"^\d{8}T", d.name):
            continue
        try:
            run_meta = json.loads((d / "run.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        started = run_meta.get("created_utc") or run_meta.get("started_utc")
        if started and started[:10] >= "2026-11-20" and run_meta.get("mode") not in ("verify", "final"):
            dirs.add(d)
    for d in sorted(dirs):
        nd = d / "search.ndjson"
        cfgpath = d / "config.yaml"
        runpath = d / "run.json"
        # Timestamped run folders are included even if their search data is missing.
        problems = []
        try:
            cfg = yaml.safe_load(cfgpath.read_text(encoding="utf-8")) or {}
        except (OSError, yaml.YAMLError):
            cfg = {}
            problems.append("config_missing_or_unreadable")
        try:
            run = json.loads(runpath.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            run = {}
            problems.append("run_metadata_missing_or_unreadable")
        if not cfg and isinstance(run.get("config"), dict):
            cfg = run["config"]
            problems.append("config_from_run_json")
        brief = cfg.get("brief") or {}
        brief = brief if isinstance(brief, dict) else {"name": str(brief)}
        obj = (
            cfg.get("objective")
            if isinstance(cfg.get("objective"), dict)
            else brief.get("objective") or {}
        )
        target = cfg.get("target") if isinstance(cfg.get("target"), dict) else brief.get("target") or {}
        const = obj.get("constancy")
        constancy = (
            "yes"
            if isinstance(const, dict) and float(const.get("weight") or 0) > 0
            else "no"
            if cfg and isinstance(obj, dict)
            else "unknown"
        )
        valid = covered = missing_dims = malformed = total = 0
        best = None
        families = Counter()
        if nd.exists():
            with nd.open(encoding="utf-8") as fh:
                for line in fh:
                    try:
                        rec = json.loads(line)
                    except ValueError:
                        malformed += 1
                        continue
                    total += 1
                    if rec.get("family"):
                        families[str(rec["family"])] += 1
                    if rec.get("ok") is not True:
                        continue
                    valid += 1
                    h = home(rec.get("metrics") or {})
                    if h is None:
                        continue
                    covered += 1
                    dims = _dims(None, rec).get("dims_mm")
                    if dims is None:
                        missing_dims += 1
                    if best is None or h[0] < best[0]:
                        best = (h[0], h[1], dims, rec.get("design_hash"), rec.get("key"))
        else:
            problems.append("search_ndjson_missing")
        if malformed:
            problems.append("malformed_records_or_live_partial_line")
        gen = cfg.get("generator") if isinstance(cfg.get("generator"), dict) else {}
        generator_rows = gen.get("rows") if isinstance(gen.get("rows"), dict) else {}
        row = dict(
            run=d.relative_to(runs_root).as_posix(),
            family_config=cfg.get("family", ""),
            generator_name=gen.get("name", ""),
            generator_kind=generator_rows.get("type", ""),
            generator_profiles=compact(
                {k: gen.get(k) for k in ("profile_h", "profile_v", "mouth") if k in gen}
            ),
            families_recorded=compact(dict(families)),
            config_name=cfg.get("name", ""),
            brief=brief.get("name", ""),
            objective_version=obj.get("version", ""),
            corridor=compact(target.get("coverage_profile")),
            constancy=constancy,
            constancy_config=compact(const),
            records=total,
            valid_records=valid,
            home_covered=covered,
            home_coverage_gap=valid - covered,
            covered_missing_size=missing_dims,
            malformed_records=malformed,
            best_design="",
            best_key="",
            best_home_fit_deg="",
            best_width_mm="",
            best_height_mm="",
            best_depth_mm="",
            best_h_angle_deg="",
            best_h_wobble_deg="",
            best_v_angle_deg="",
            best_v_wobble_deg="",
            notes=";".join(problems),
        )
        if best:
            row.update(best_design=best[3], best_key=best[4], best_home_fit_deg=round(best[0], 4))
            for k, v in zip(
                ("best_h_angle_deg", "best_h_wobble_deg", "best_v_angle_deg", "best_v_wobble_deg"),
                best[1],
            ):
                row[k] = round(v, 4)
            if best[2]:
                for k, v in zip(("best_width_mm", "best_height_mm", "best_depth_mm"), best[2]):
                    row[k] = v
        rows.append(row)
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(
        "runs",
        len(rows),
        "valid_records",
        sum(r["valid_records"] for r in rows),
        "home_covered",
        sum(r["home_covered"] for r in rows),
        "home_coverage_gap",
        sum(r["home_coverage_gap"] for r in rows),
        "missing_size",
        sum(r["covered_missing_size"] for r in rows),
    )
    print(
        "constancy",
        dict(Counter(r["constancy"] for r in rows)),
        "no_ndjson",
        sum("search_ndjson_missing" in r["notes"] for r in rows),
        "malformed",
        sum(r["malformed_records"] for r in rows),
    )
    print("output", OUT)


if __name__ == "__main__":
    main()
