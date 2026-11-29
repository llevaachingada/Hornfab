r"""Mechanical promotion gates for directional-sculpt throat waves (CPU; reads saved results; no solve).

Thresholds are PREDECLARED here (2026-11-29, before any wave-1 result was read) and must not be tuned after
looking at a wave. Change them only in a new dated version with the reason written in the runbook.

Stage 1  screen   (runs/<bank>_screen/<case>/result.json vs the parent's control screen J, default E6 8.120115...)
  S1  dJ = J - J_control <= -0.10   (measured E6-family mesh drift of J is <= 0.02; 0.10 ~ 5x that)
  -> PROMOTE_TO_LADDER when S1 passes. Every case is still listed with its terms.

Stage 2  HF sweep (runs/<ladder>_hf_sweep/<case>/response.npz + traces.npz vs the parent's own L3 sweep, same solve
         14daeb1450c9)
  G1 neck   no on-axis neck node at or below 10 kHz (tools.analysis.directional_axis_probe, node < 0 dB)
  G2 gain   mean H -6 dB width over 5.3-7.5 kHz >= control + 2.0 deg            (the effect worth having)
  G3 beam   min H and min V -6 dB width over 8-10 kHz >= control min - 3.0 deg   (no new / deeper beaming)
  G4 DI     max DI over 8-10 kHz <= control max + 0.5 dB
  G5 axis   |axis level - control| <= 1.5 dB at every sample 4-10 kHz            (no on-axis dip/peak)
  -> CANDIDATE when G1-G5 all pass; otherwise list the failing gates (that is the design feedback).

The thresholds are ABSOLUTE and predeclared; every comparison is relative to the PARENT, so the reference is a switch
(--parent-screen RESULT_JSON, --parent-sweep CASE_DIR; defaults are the E6 control) and never a re-tuning.

    .venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate screen --dir runs/<bank>_screen
    .venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate sweep --dir runs/<ladder>_hf_sweep
    .venv\Scripts\python.exe -B -m tools.analysis.directional_wave_gate screen --dir runs/<bank>_screen \
        --parent-screen runs/<parents>_baseline/<parent>/result.json
Writes <dir>/gate.json and prints a table. Sweep stage caches directional_report sidecars in <dir>/_reports/ and
axis probes in <dir>/_probe/ (probe ~4 min per case on CPU).
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from tools.analysis.directional_cohort_compare import rows_for

ROOT = Path(__file__).resolve().parents[2]
E6_SCREEN = ROOT / "runs/directional_sculpt_relief_screen_2026-11-28/E6_replay/result.json"
E6_SWEEP = ROOT / "runs/directional_sculpt_hf_sweep_2026-11-28/E6_replay__epw10_ts0.75"
TH = {"S1_dJ": -0.10, "G1_node_hz": 10000.0, "G2_gain_deg": 2.0, "G3_beam_deg": 3.0, "G4_di_db": 0.5, "G5_axis_db": 1.5,
      "gain_band_hz": (5300.0, 7500.0), "beam_band_hz": (8000.0, 10000.0), "axis_band_hz": (4000.0, 10000.0)}
TERMS = ("diag", "dislope", "distd", "flat", "load", "offaxis_smooth", "rip", "cd_lw", "cd_di_std", "di_roughness")


def screen(d: Path, parent_screen: Path = E6_SCREEN) -> dict:
    e6 = json.loads(parent_screen.read_text())
    out = {"control_J": e6["J_v11"], "thresholds": TH, "cases": {}}
    print(f"{'case':28s} {'J':>8s} {'dJ':>7s}  verdict   " + " ".join(f"{t[:8]:>8s}" for t in TERMS))
    for p in sorted(d.glob("*/result.json")):
        r = json.loads(p.read_text())
        if r.get("status") != "ok":
            out["cases"][p.parent.name] = {"status": r.get("status"), "error": r.get("error")}
            print(f"{p.parent.name:28s} {r.get('status')} {r.get('error', '')}")
            continue
        dj = r["J_v11"] - e6["J_v11"]
        v = "PROMOTE_TO_LADDER" if dj <= TH["S1_dJ"] else "hold"
        out["cases"][p.parent.name] = {"J": r["J_v11"], "dJ": dj, "verdict": v, "mesh_sha256": r["input_mesh_sha256"],
                                      "terms": {t: r["terms"][t] for t in TERMS}}
        print(f"{p.parent.name:28s} {r['J_v11']:8.4f} {dj:+7.3f}  {v:9s} "
              + " ".join(f"{r['terms'][t] - e6['terms'][t]:+8.3f}" for t in TERMS))
    print("(term columns are case minus E6)")
    return out


def _report(case_dir: Path, cache: Path) -> dict:
    side = cache / f"{case_dir.name}.json"
    if not side.exists():
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", "-m", "tools.analysis.directional_report", str(case_dir / "response.npz"),
                        "--out", str(side), "--band", "hf1", "4000", "8000", "--band", "hf2", "8000", "12000.1",
                        "--target-ellipse", "80", "50", "0"], check=True, cwd=ROOT, capture_output=True)
    rows = rows_for(case_dir.name, json.loads(side.read_text()))
    return {k: np.array([r[k] for r in rows], float) for k in rows[0] if k != "case"}


def _probe(case_dir: Path, cache: Path) -> dict:
    side = cache / f"{case_dir.name}.json"
    if not side.exists():
        cache.mkdir(parents=True, exist_ok=True)
        subprocess.run([sys.executable, "-B", "-m", "tools.analysis.directional_axis_probe", str(case_dir),
                        "--out", str(side)], check=True, cwd=ROOT, capture_output=True)
    return json.loads(side.read_text())[case_dir.name]


def sweep(d: Path, parent_sweep: Path = E6_SWEEP) -> dict:
    e6_cache = parent_sweep.parent
    ref = _report(parent_sweep, e6_cache / "_reports")
    f = ref["f_hz"]

    def band(lo_hi):
        return (f >= lo_hi[0]) & (f <= lo_hi[1])
    gb, bb, ab = band(TH["gain_band_hz"]), band(TH["beam_band_hz"]), band(TH["axis_band_hz"])
    try:
        ref_label = str(parent_sweep.relative_to(ROOT))
    except ValueError:
        ref_label = str(parent_sweep)
    out = {"thresholds": TH, "reference": ref_label, "cases": {}}
    print(f"{'case':34s} G1 neck      G2 gain     G3 beam(H/V)      G4 DI      G5 axis    verdict")
    for p in sorted(d.glob("*/result.json")):
        r = json.loads(p.read_text())
        cd = p.parent
        if r.get("status") != "ok" or r.get("tier") != "hf_sweep_report_only":
            continue
        x = _report(cd, d / "_reports")
        if not np.array_equal(x["f_hz"], f):
            raise ValueError(f"{cd.name}: frequency grid differs from the E6 reference sweep")
        pr = _probe(cd, d / "_probe")
        node = pr["first_node_hz"]
        g = {"G1": node is None or node > TH["G1_node_hz"],
             "G2": np.nanmean(x["w6_0.0"][gb]) - np.nanmean(ref["w6_0.0"][gb]) >= TH["G2_gain_deg"],
             "G3": (np.nanmin(x["w6_0.0"][bb]) >= np.nanmin(ref["w6_0.0"][bb]) - TH["G3_beam_deg"]
                    and np.nanmin(x["w6_90.0"][bb]) >= np.nanmin(ref["w6_90.0"][bb]) - TH["G3_beam_deg"]),
             "G4": np.nanmax(x["di_db"][bb]) <= np.nanmax(ref["di_db"][bb]) + TH["G4_di_db"],
             "G5": np.nanmax(np.abs(x["axis_db_unit_v"][ab] - ref["axis_db_unit_v"][ab])) <= TH["G5_axis_db"]}
        vals = {"first_node_hz": node, "worst_neck_db": pr["worst_neck_min_db"],
                "gain_deg": float(np.nanmean(x["w6_0.0"][gb]) - np.nanmean(ref["w6_0.0"][gb])),
                "beam_min_h_deg": float(np.nanmin(x["w6_0.0"][bb])), "beam_min_v_deg": float(np.nanmin(x["w6_90.0"][bb])),
                "e6_beam_min_h_deg": float(np.nanmin(ref["w6_0.0"][bb])), "e6_beam_min_v_deg": float(np.nanmin(ref["w6_90.0"][bb])),
                "di_max_8_10k": float(np.nanmax(x["di_db"][bb])), "e6_di_max_8_10k": float(np.nanmax(ref["di_db"][bb])),
                "axis_max_abs_delta_db": float(np.nanmax(np.abs(x["axis_db_unit_v"][ab] - ref["axis_db_unit_v"][ab])))}
        verdict = "CANDIDATE" if all(g.values()) else "fail " + ",".join(k for k, ok in g.items() if not ok)
        out["cases"][cd.name] = {"gates": {k: bool(v) for k, v in g.items()}, "values": vals, "verdict": verdict}
        print(f"{cd.name:34s} {str(node):>9s}  {vals['gain_deg']:+6.1f} deg  "
              f"{vals['beam_min_h_deg']:5.1f}/{vals['beam_min_v_deg']:5.1f} (E6 {vals['e6_beam_min_h_deg']:.0f}/"
              f"{vals['e6_beam_min_v_deg']:.0f})  {vals['di_max_8_10k']:5.1f}  {vals['axis_max_abs_delta_db']:5.2f}  {verdict}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stage", choices=("screen", "sweep"))
    ap.add_argument("--dir", required=True, type=Path)
    ap.add_argument("--parent-screen", type=Path, default=E6_SCREEN,
                    help="the parent control's screen result.json (default: the E6 control)")
    ap.add_argument("--parent-sweep", type=Path, default=E6_SWEEP,
                    help="the parent control's L3 HF sweep case dir (default: the E6 control)")
    a = ap.parse_args(argv)
    d = a.dir if a.dir.is_absolute() else ROOT / a.dir
    if a.stage == "screen":
        ps = a.parent_screen if a.parent_screen.is_absolute() else ROOT / a.parent_screen
        res = screen(d, ps)
    else:
        pw = a.parent_sweep if a.parent_sweep.is_absolute() else ROOT / a.parent_sweep
        res = sweep(d, pw)
    (d / "gate.json").write_text(json.dumps(res, indent=1, default=str) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
