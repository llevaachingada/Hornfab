"""Replay the Dec-10 -> Dec-11 seed lineage for the audit, and record it.

04d3561b8b20 (2026-12-10, cb8e6f) -> cd7f1fa3199c (seed of f95f7c, in 4b1fea) -> e914a2d42736.
The 02_ACOUSTIC_PROGRESS lineage sentence cited cd7f1f's W1 numbers without a stored artifact;
this script produces one (data/lineage_probe.csv) so the claim is reproducible.

CPU-only, read-only: measure_home over stored response.npz, official HOME_POLICY_V1.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
DATA = Path(__file__).resolve().parents[1] / "data"
sys.path.insert(0, str(ROOT))
from hornlab_search.metrics.home_measurement import HOME_POLICY_V1, measure_home  # noqa: E402

CASES = [
    ("04d3561b8b20", "runs/20261210T081511Z-screen-cb8e6f/designs/04d3561b8b20"),
    ("cd7f1fa3199c", "runs/20261210T110453Z-screen-4b1fea/designs/cd7f1fa3199c"),
    ("e914a2d42736", "runs/20261211T144842Z-screen-f95f7c/designs/e914a2d42736"),
]


def main() -> None:
    rows = []
    for dh, rel in CASES:
        p = ROOT / rel / "response.npz"
        z = np.load(p, allow_pickle=False)
        m = measure_home(
            h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
            v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
            policy=HOME_POLICY_V1,
        )
        rows.append({
            "design_hash": dh,
            "path": rel,
            "status": m.status,
            "profile_id": m.policy_id,
            "h_mean_deg": m.h.mean.value,
            "h_rms_deg": m.h.rms.value,
            "v_mean_deg": m.v.mean.value,
            "v_rms_deg": m.v.rms.value,
            "worst_rms_deg": max(m.h.rms.value, m.v.rms.value) if m.h.rms.value is not None else None,
            "source": "measure_home(HOME_POLICY_V1) on stored response.npz",
        })
    with (DATA / "lineage_probe.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    for r in rows:
        print(r["design_hash"], r["status"], round(r["h_mean_deg"], 2), round(r["h_rms_deg"], 2),
              round(r["v_mean_deg"], 2), round(r["v_rms_deg"], 2), round(r["worst_rms_deg"], 3))


if __name__ == "__main__":
    main()
