"""CPU readout for a campaign night: W1 (HOME_POLICY_V1) on every job's run rows and verify responses.

    .venv\\Scripts\\python.exe docs/evidence/campaign_home_2026-12-11/readout.py <night>

Writes docs/evidence/campaign_home_2026-12-11/READOUT_<night>.md. Ranking = eligible (H 75-85, V 45-55) then
worst-plane RMS (R-03). Also reports which designs would pass with V widened to 45-60 (owner allowance,
2026-12-10) and the width class (<=400, <=420, >420 mm). J/F are listed only within their own job.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

from hornlab_search.metrics import home_measurement as hm

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def w1(npz: Path):
    z = np.load(npz)
    m = hm.measure_home(h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
                        v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                        policy=hm.HOME_POLICY_V1)
    k = hm.measurement_order_key(m)
    if k.worst_plane_rms_deg is None:
        return None
    return dict(h=m.h.mean.value, hr=m.h.rms.value, v=m.v.mean.value, vr=m.v.rms.value,
                worst=k.worst_plane_rms_deg, n=len(z["freqs_hz"]))


def width_of(design_dir: Path) -> float | None:
    try:
        meta = json.loads((design_dir / "mesh_meta.json").read_text(encoding="utf-8"))
        bbox = meta["result"]["bbox_m"]
        return 2000.0 * float(bbox[1][0] if isinstance(bbox[0], list) else bbox[3])
    except Exception:  # noqa: BLE001 - size is optional in the readout
        return None


def main(night: str) -> None:
    summ = ROOT / "runs/nights" / night / "summary.jsonl"
    rows = [json.loads(s) for s in summ.read_text(encoding="utf-8-sig").splitlines() if s.strip()] if summ.is_file() else []
    out = []
    for r in rows:
        rd = r.get("run_dir")
        if not rd or not Path(rd).is_dir():
            continue
        rd = Path(rd)
        for npz in list(rd.glob("designs/*/response.npz")) + list(rd.glob("verify/**/response.npz")):
            res = w1(npz)
            if res is None:
                continue
            tier = "verify" if "verify" in npz.parts else "screen"
            out.append(dict(job=r["id"], design=npz.parent.name, tier=tier, width=width_of(npz.parent), **res))
    best = {}
    for o in out:
        key = (o["design"], o["tier"])
        if key not in best or o["worst"] < best[key]["worst"]:
            best[key] = o
    items = sorted(best.values(), key=lambda o: (not (75 <= o["h"] <= 85 and 45 <= o["v"] <= 55), o["worst"]))
    lines = [f"# W1 readout - {night}", "", "Eligible = H 75-85, V 45-55 (V45-60 column = owner allowance).", "",
             "| Job | Design | Tier | Width mm | H | V | Worst RMS | Eligible | V45-60 | Bins |", "|---|---|---|---|---|---|---|---|---|---|"]
    for o in items[:60]:
        el = 75 <= o["h"] <= 85 and 45 <= o["v"] <= 55
        el60 = 75 <= o["h"] <= 85 and 45 <= o["v"] <= 60
        w = "-" if o["width"] is None else f"{o['width']:.0f}"
        lines.append(f"| {o['job']} | `{o['design']}` | {o['tier']} | {w} | {o['h']:.1f}+/-{o['hr']:.2f} | "
                     f"{o['v']:.1f}+/-{o['vr']:.2f} | {o['worst']:.2f} | {'yes' if el else 'no'} | {'yes' if el60 else 'no'} | {o['n']} |")
    (HERE / f"READOUT_{night}.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[:20]))


if __name__ == "__main__":
    main(sys.argv[1])
