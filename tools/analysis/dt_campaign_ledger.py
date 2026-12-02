r"""Directional-throat generated-family campaign ledger (V2/V3/V4/V5 + parent controls), CPU only.

One row per evaluation attempt found in ``runs/**/search.ndjson`` whose recipe is a registered
directional generated family (rows type ``directional_throat_v2/v3/v4/v5`` or ``directional_parent_v1``),
INCLUDING refused/failed attempts with their exact error. Every successful row carries:

- identity: family, implementation digest, design/mesh/solve hash, run dir, config name, seed, eval n,
  source class (cma | sobol | seed | baseline | calibration), mesh policy (epw, rear factor, throat res);
- the full knob vector (recipe) and objective version, J and all six v11 components;
- REALIZED geometry, rebuilt deterministically from the saved recipe through the family resolver
  (never the commanded knob): H/V minimum radius and station, diagonal radius at the H waist, section
  area profile (min, station, at source, ratio), measured transverse crest radius at the realized H waist
  (polar r''), section radii at the waist every 15 deg, H radius at fixed stations; all also normalized
  by the driver radius r0 and the core depth;
- runtime (mesh/solve/total s) and peak VRAM.

Descriptors are cached by design hash (``<out>/descriptor_cache.json``); refusals are rows, not gaps.
HF gate margins are joined only when a measured file exists; absent = ``null`` (never a pass or fail).

    .venv\Scripts\python.exe -B -m tools.analysis.dt_campaign_ledger --out docs/evidence/directional_campaign_2026-11-30
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[2]
FAMILIES = {"directional_throat_v2", "directional_throat_v3", "directional_throat_v4",
            "directional_throat_v5", "directional_parent_v1"}
TERMS = ("cov_profile", "rip", "flat", "load", "dislope", "di_roughness", "flat_cv", "cd_lw", "cd_di_std",
         "cd_nacc", "cd_offaxis")


def _family_module(kind):
    from hornlab_search.design.generators import family_registry
    for fam in family_registry.generated_knobs_families():
        if getattr(fam, "KIND", None) == kind:
            return fam
    raise KeyError(kind)


def _source_class(run: Path, cfg: dict) -> str:
    name = str(cfg.get("name", ""))
    p = run.as_posix()
    if "dt_A4_calib" in p:
        return "calibration"
    if "sobol" in name:
        return "sobol"
    if name.startswith("dt_parent_"):
        return "baseline"
    algo = (cfg.get("search") or {}).get("algorithm")
    return "cma" if algo else "seed"


def _realized(inner: np.ndarray, r0: float) -> dict:
    """Realized descriptors from the quarter inner sheet (n_phi, n_s, 3); phi index 0 = H (y=0)."""
    x, y, z = inner[..., 0], inner[..., 1], inner[..., 2]
    r = np.hypot(x, y)
    phi = np.arctan2(y, x)
    zH = z[0]
    fwd = np.concatenate([[True], np.diff(zH) > 0])          # forward core only (before rollback)
    core = np.where(np.cumprod(fwd).astype(bool))[0]
    zc = zH[core]
    z_src, z_end = float(zc[0]), float(zc[-1])
    depth = z_end - z_src
    zs = np.linspace(z_src, z_end, 400)
    # Interpolate every meridian onto common stations (forward part of each meridian).
    R = np.empty((inner.shape[0], zs.size))
    for i in range(inner.shape[0]):
        zi = z[i]; ri = r[i]
        f = np.concatenate([[True], np.diff(zi) > 0])
        k = np.where(np.cumprod(f).astype(bool))[0]
        R[i] = np.interp(zs, zi[k], ri[k])
    ph = phi[:, 0]
    rH, rV = R[0], R[-1]
    iH, iV = int(np.argmin(rH)), int(np.argmin(rV))
    area = 4.0 * 0.5 * np.trapezoid(R ** 2, ph, axis=0)       # quarter polar area x 4
    iA = int(np.argmin(area))
    # transverse crest radius at the realized H waist (even extension about phi=0)
    sec = R[:, iH]
    h = float(ph[1] - ph[0])
    r_0, r_1 = sec[0], sec[1]
    r2 = 2.0 * (r_1 - r_0) / (h * h)                          # even function: r(h) = r0 + r'' h^2 / 2
    crest = float(r_0 * r_0 / (r2 - r_0)) if r2 > r_0 else float("inf")
    ang = {f"r_w_{d:02d}deg": float(np.interp(math.radians(d), ph, sec)) for d in range(0, 91, 15)}
    st = {f"rH_z{int(zz)}": float(np.interp(zz, zs, rH)) for zz in (25, 50, 75, 100, 150)}
    idiag = int(np.argmin(np.abs(ph - math.pi / 4)))
    return dict(
        h_min_mm=float(rH[iH]), h_min_z_mm=float(zs[iH]), v_min_mm=float(rV[iV]), v_min_z_mm=float(zs[iV]),
        diag_at_h_waist_mm=float(R[idiag, iH]), area_min_mm2=float(area[iA]), area_min_z_mm=float(zs[iA]),
        area_source_mm2=float(area[0]), area_min_ratio=float(area[iA] / area[0]),
        crest_radius_measured_mm=crest, core_depth_mm=depth,
        h_min_over_r0=float(rH[iH] / r0), h_min_z_over_depth=float((zs[iH] - z_src) / depth),
        area_min_z_over_depth=float((zs[iA] - z_src) / depth), crest_over_r0=crest / r0,
        aspect_v_over_h_at_waist=float(R[-1, iH] / rH[iH]), **ang, **st)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=ROOT / "docs/evidence/directional_campaign_2026-11-30")
    ap.add_argument("--runs", type=Path, default=ROOT / "runs")
    ap.add_argument("--since", default="20261130", help="only run dirs whose name/path sorts >= this tag (date)")
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    cache_p = a.out / "descriptor_cache.json"
    cache = json.loads(cache_p.read_text()) if cache_p.exists() else {}
    rows = []
    runs = sorted({p.parent for p in a.runs.rglob("search.ndjson")})
    for run in runs:
        if "invalid_cache_hit" in run.as_posix():
            continue
        tag = run.name.split("-")[0]
        if tag[:8].isdigit() and tag[:8] < a.since:
            continue
        cfgp = run / "config.yaml"
        if not cfgp.exists():
            continue
        cfg = yaml.safe_load(cfgp.read_text())
        kind = (((cfg.get("generator") or {}).get("rows")) or {}).get("type")
        if kind not in FAMILIES:
            continue
        mesh = cfg.get("mesh") or {}
        src = _source_class(run, cfg)
        r0 = float(cfg["generator"]["rows"]["parent_spec"]["r0"])
        for line in (run / "search.ndjson").read_text().splitlines():
            if not line.strip():
                continue
            ev = json.loads(line)
            gen = ev.get("generator") or {}
            row = dict(
                run=run.relative_to(ROOT).as_posix(), config=cfg.get("name"), family=kind, source=src,
                parent_id=cfg["generator"]["rows"].get("parent_id"), seed=(cfg.get("search") or {}).get("seed"),
                n=ev.get("n"), mode=ev.get("mode"), ok=bool(ev.get("ok")), error=ev.get("error"),
                kind=ev.get("kind"), cached=ev.get("cached"), design_hash=ev.get("design_hash"),
                mesh_hash=ev.get("mesh_hash"), solve_hash=ev.get("solve_hash"),
                epw=mesh.get("epw"), rear_res_factor=mesh.get("rear_res_factor", 1.0),
                res_throat_mm=(ev.get("res_mm") or {}).get("throat"), n_dof=ev.get("n_dof"),
                objective_version=ev.get("objective_version"), J=ev.get("objective"),
                seconds_total=(ev.get("seconds") or {}).get("total"), seconds_solve=(ev.get("seconds") or {}).get("solve"),
                peak_vram_mb=ev.get("peak_vram_mb"), r0_mm=r0,
                knobs=gen.get("knobs"))
            for t in TERMS:
                row[f"t_{t}"] = (ev.get("terms") or {}).get(t)
            impl = ((((ev.get("params") or {}).get("grid") or {}).get("rows")) or {}).get("implementation_sha256")
            row["implementation_sha256"] = impl
            dh = ev.get("design_hash")
            if row["ok"] and dh:
                if dh not in cache:
                    try:
                        fam = _family_module(kind)
                        g = fam.resolve_grid(ev["params"]["grid"], cfg.get("brief"))
                        cache[dh] = _realized(np.asarray(g["inner_points"]), r0)
                    except Exception as exc:      # noqa: BLE001 - recorded, never hidden
                        cache[dh] = {"descriptor_error": f"{type(exc).__name__}: {exc}"}
                row.update(cache[dh])
            row["hf_gate"] = None                  # unmeasured HF is unknown, never pass/fail
            rows.append(row)
    cache_p.write_text(json.dumps(cache, indent=0))
    with (a.out / "ledger.jsonl").open("w") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    cols = sorted({k for r in rows for k in r if k != "knobs"})
    first = ["run", "config", "family", "source", "parent_id", "n", "ok", "error", "J", "design_hash"]
    cols = first + [c for c in cols if c not in first]
    with (a.out / "ledger.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    # summary
    by = {}
    for r in rows:
        k = (r["family"], r["parent_id"], r["source"])
        by.setdefault(k, []).append(r)
    lines = ["# Directional campaign ledger summary", "",
             "| family | parent | source | attempts | ok | unique ok designs | best J | median J |", "|---|---|---|---|---|---|---|---|"]
    for k, rs in sorted(by.items(), key=lambda kv: [str(x) for x in kv[0]]):
        ok = [r for r in rs if r["ok"] and r["J"] is not None]
        uniq = {r["design_hash"]: r["J"] for r in ok}
        js = sorted(uniq.values())
        lines.append(f"| {k[0]} | {k[1]} | {k[2]} | {len(rs)} | {len(ok)} | {len(uniq)} | "
                     f"{js[0]:.4f} | {js[len(js)//2]:.4f} |" if js else f"| {k[0]} | {k[1]} | {k[2]} | {len(rs)} | 0 | 0 | - | - |")
    (a.out / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
