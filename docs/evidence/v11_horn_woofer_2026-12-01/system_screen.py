r"""Horn x woofer system screen for the 2026-12-01 winners (CPU; the repo's own system lane, no new physics).

For each (label, run dir, design hash) and each catalogue woofer it runs the frozen system-layer pilot
(`python -m hornlab_search.system.cli pilot`, spec examples/systems/two_way_80x50_700_research.yaml): vented-box
candidates for that woofer's own T/S, low-frequency headroom, and the crossover directivity screen (horn -6 dB width at
700/1000/1300 Hz vs the woofer's ideal-piston width from its Sd). Report-only: no coherent sum, no system score, no
installed directivity (the pilot refuses those claims by contract). Writes into the isolated system store.

    .venv\Scripts\python.exe -B docs/evidence/v11_horn_woofer_2026-12-01/system_screen.py --horn LABEL=RUN:HASH ...
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
PY = str(ROOT / ".venv" / "Scripts" / "python.exe")
SPEC = "examples/systems/two_way_80x50_700_research.yaml"
STORE = "system_runs/v11_horn_woofer_2026-12-01"
DRIVERS = ("faitalpro_10pr300", "faitalpro_10pr320", "faitalpro_12pr300", "faitalpro_12pr320")


def _cli(args: list[str]) -> str:
    r = subprocess.run([PY, "-m", "hornlab_search.system.cli", *args], cwd=ROOT, capture_output=True, text=True,
                       timeout=600)
    if r.returncode != 0:
        raise RuntimeError(f"system cli {args[0]} rc={r.returncode}: {r.stderr[-400:]}")
    return r.stdout


def asset_for(run: str, h: str) -> dict:
    d = json.loads(_cli(["list-assets", "--runs-root", run, "--limit", "100000"]))
    rows = [a for a in d.get("rows", []) if a.get("design_hash") == h]
    if not rows:
        raise SystemExit(f"{run}: no saved asset for {h}")
    return rows[0]


def latest_manifest(after: set[Path]) -> Path:
    cands = set((ROOT / STORE).rglob("manifest.json")) - after
    if len(cands) != 1:
        raise RuntimeError(f"expected one new manifest, found {len(cands)}")
    return cands.pop()


def summarize(manifest: Path) -> dict:
    p = json.loads(manifest.read_text(encoding="utf-8"))["payload"]
    rows = json.loads(p["rows"]) if isinstance(p["rows"], str) else p["rows"]
    xs = rows[0]["crossover_screen"] if rows else {}
    ok_lf = [r for r in rows if r["lf_headroom"] == "PASS" and r["feasible_construction"] == "PASS"]
    best = min(ok_lf, key=lambda r: r["numeric_axes"]["net_volume_l"]) if ok_lf else None
    xo = {}
    for f, hb in (xs.get("horn_bw_deg") or {}).items():
        pb = (xs.get("piston_bw_deg") or {}).get(f)
        xo[f] = {"horn_bw": None if hb is None else round(hb, 1),
                 "piston_bw": None if pb is None or pb != pb else round(pb, 1),
                 "mismatch": None if pb is None or pb != pb or hb is None else round(abs(pb - hb), 1)}
    return {"manifest": manifest.relative_to(ROOT).as_posix(), "n_boxes": len(rows), "n_lf_pass": len(ok_lf),
            "smallest_lf_pass_box": None if best is None else {
                "net_volume_l": best["numeric_axes"]["net_volume_l"], "f3_hz": round(best["numeric_axes"]["f3_hz"], 1),
                "margin_40hz_db": round(best["numeric_axes"]["margin_40hz_db"], 2),
                "external_mm": [round(v) for v in best["candidate"]["external_mm"]],
                "tuning_hz": round(best["candidate"]["derived_tuning_hz"], 1)},
            "xo_screen": xo, "mismatch_flag_deg": xs.get("bw_mismatch_flag_deg"),
            "crossover_physics": sorted({r["crossover_physics"] for r in rows})}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--horn", action="append", required=True, metavar="LABEL=RUN:HASH")
    ap.add_argument("--out", type=Path, default=HERE / "system_screen.json")
    a = ap.parse_args(argv)
    res = {"spec": SPEC, "drivers": list(DRIVERS), "horns": {}}
    if a.out.exists():
        res = json.loads(a.out.read_text())
    for item in a.horn:
        label, _, rest = item.partition("=")
        run, _, h = rest.partition(":")
        asset = asset_for(run, h)
        res["horns"][label] = {"run": run, "design_hash": h, "asset_id": asset["asset_id"],
                               "asset_quality": asset.get("quality"), "drivers": {}}
        for drv in DRIVERS:
            before = set((ROOT / STORE).rglob("manifest.json"))
            _cli(["pilot", "--spec", SPEC, "--driver-stem", drv, "--asset-id", asset["asset_id"], "--runs-root", run,
                  "--out", STORE])
            res["horns"][label]["drivers"][drv] = summarize(latest_manifest(before))
            s = res["horns"][label]["drivers"][drv]
            print(f"{label:10s} {drv:18s} lf_pass {s['n_lf_pass']}/{s['n_boxes']} "
                  f"box {s['smallest_lf_pass_box'] and s['smallest_lf_pass_box']['net_volume_l']} L | XO "
                  + " ".join(f"{f[:-2]}:{v['horn_bw']}/{v['piston_bw']}" for f, v in s["xo_screen"].items()), flush=True)
    a.out.write_text(json.dumps(res, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
