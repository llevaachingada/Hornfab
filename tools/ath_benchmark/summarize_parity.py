"""Print a parity report JSON as a fixed-width table (mm)."""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(path: Path) -> None:
    r = json.loads(path.read_text(encoding="utf-8"))
    print(f"{'z':>6} {'rH_ath':>7} {'rH_nat':>7} {'rV_ath':>7} {'rV_nat':>7} "
          f"{'rD_ath':>7} {'rD_nat':>7} {'dmax':>6} {'drms':>6} {'dmean':>7}")
    for s in r["stations"]:
        if s["status"] != "ok":
            print(f"{s['z_mm']:6.1f}   no section")
            continue
        print(
            f"{s['z_mm']:6.1f} {s['r_h_ath']:7.3f} {s['r_h_native']:7.3f} "
            f"{s['r_v_ath']:7.3f} {s['r_v_native']:7.3f} "
            f"{s['r_d_ath']:7.3f} {s['r_d_native']:7.3f} "
            f"{s['dr_max_mm']:6.3f} {s['dr_rms_mm']:6.3f} {s['dr_signed_mean_mm']:7.3f}"
        )
    pc = r["pointcloud"]
    print(
        f"point cloud: native->ath rms {pc['native_to_ath']['rms_mm']:.3f} "
        f"p95 {pc['native_to_ath']['p95_mm']:.3f} max {pc['native_to_ath']['max_mm']:.3f}; "
        f"ath->native rms {pc['ath_to_native']['rms_mm']:.3f} "
        f"max {pc['ath_to_native']['max_mm']:.3f} (z<= {pc['z_clip_mm']:.1f} mm)"
    )
    print("bbox ath   ", [round(v, 2) for v in r["bbox_ath_mm"]])
    print("bbox native", [round(v, 2) for v in r["bbox_native_mm"]])


if __name__ == "__main__":
    main(Path(sys.argv[1]))
