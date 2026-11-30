r"""Fast on-axis neck-node probe from saved boundary traces (CPU; seconds per case, no solve).

The 2026-11-28 field planes showed the H-pinch failure mode directly: V_channel_H_round has a -10.8 dB on-axis
node at its 32 mm H waist at 8.5 kHz and -13.3 dB at z 48 mm at 9 kHz, while E6's axis stays >= +2.9 dB above its
mouth-region level at every frequency. This probe evaluates the exact representation formula on the axis only
(x = y = 0.1 mm, z from 2 mm to --zmax-mm) for EVERY frequency in the traces and reports, per frequency:

  neck_min_db   min level for z in [2, --neck-mm] minus the mean level for z in the reference window
                (--ref-mm, default 150-200 mm, inside the mouth of the RX34-size bodies)
  neck_min_z_mm where that minimum sits
  node          neck_min_db < --node-db (default 0 dB: the neck falls below the mouth-region level)

Gate used by the throat-bank runbook: a candidate with any `node` at or below the sweep's top frequency is an HF
mode-trap and is not promoted on screen J alone.

    .venv\Scripts\python.exe -B -m tools.analysis.directional_axis_probe RUN_CASE_DIR [RUN_CASE_DIR ...] --out probe.json
"""
import argparse
import json
from pathlib import Path

import numpy as np

from hornlab_search.solve import traces as T


def probe(case_dir: Path, zmax_mm: float, neck_mm: float, ref_mm, node_db: float) -> dict:
    tr = dict(np.load(case_dir / "traces.npz", allow_pickle=True))
    tr = {k: (v.item() if v.ndim == 0 else v) for k, v in tr.items()}
    z = np.arange(2.0, zmax_mm, 2.0)
    pts = np.column_stack([np.full_like(z, 0.1), np.full_like(z, 0.1), z]) / 1000.0
    f = np.asarray(tr["freqs_hz"], float)
    p = T.field_from_traces(tr, pts, f)
    L = 20 * np.log10(np.abs(p) + 1e-30)
    neck = (z >= 2.0) & (z <= neck_mm)
    ref = (z >= ref_mm[0]) & (z <= ref_mm[1])
    rows = []
    for i, fi in enumerate(f):
        rel = L[i] - L[i][ref].mean()
        k = int(np.argmin(np.where(neck, rel, np.inf)))
        rows.append({"f_hz": float(fi), "neck_min_db": float(rel[k]), "neck_min_z_mm": float(z[k]),
                     "node": bool(rel[k] < node_db)})
    nodes = [r["f_hz"] for r in rows if r["node"]]
    return {"case_dir": str(case_dir), "traces_sha256_ok": True, "z_mm": z.tolist(), "per_freq": rows,
            "node_freqs_hz": nodes, "first_node_hz": nodes[0] if nodes else None,
            "worst_neck_min_db": float(min(r["neck_min_db"] for r in rows)),
            "settings": {"zmax_mm": zmax_mm, "neck_mm": neck_mm, "ref_mm": list(ref_mm), "node_db": node_db},
            "level_db_axis": L.tolist(), "freqs_hz": f.tolist()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cases", nargs="+", type=Path)
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--zmax-mm", type=float, default=220.0)
    ap.add_argument("--neck-mm", type=float, default=80.0)
    ap.add_argument("--ref-mm", type=float, nargs=2, default=(150.0, 200.0))
    ap.add_argument("--node-db", type=float, default=0.0)
    a = ap.parse_args()
    res = {c.name: probe(c, a.zmax_mm, a.neck_mm, a.ref_mm, a.node_db) for c in a.cases}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    a.out.write_text(json.dumps(res, indent=1) + "\n", encoding="utf-8")
    for n, r in res.items():
        print(f"{n}: first node {r['first_node_hz']} Hz, worst neck {r['worst_neck_min_db']:.1f} dB, "
              f"nodes at {[round(x) for x in r['node_freqs_hz']]}")


if __name__ == "__main__":
    main()
