"""W1 readout (CPU, read-only): measure every verify-tier response of the Home leaders and refill arms
with metrics/home_measurement.HOME_POLICY_V1 and write W1_READOUT.md beside this file.

Headline width = first connected -6 dB crossing each side of on-axis (D-05); outermost width is not
used. Ranking = worst-plane RMS, then symmetric RMS (R-03). This is a research readout: W1 is not
wired into production scoring and J is not compared across briefs.

    .venv\\Scripts\\python.exe docs/evidence/refill_home_2026-12-11/w1_readout.py
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from hornlab_search.metrics import home_measurement as hm

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
GLOBS = (
    "runs/nights/home_extension_2026-12-09/integrated_refine/*/verify/*/designs/*/response.npz",
    "runs/2026121*-screen-*/verify/designs/*/response.npz",
    "runs/2026121*-verify-*/designs/*/response.npz",
)


def size_of(npz: Path) -> str:
    meta = npz.parent / "design.json"
    try:
        d = json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return ""
    for key in ("size_mm", "outer_size_mm", "bbox_mm"):
        v = d.get(key)
        if isinstance(v, (list, tuple)) and len(v) == 3:
            return " x ".join(f"{float(x):.0f}" for x in v)
    return ""


def main() -> None:
    seen, rows = set(), []
    for pat in GLOBS:
        for npz in sorted(ROOT.glob(pat)):
            design = npz.parent.name
            z = np.load(npz)
            m = hm.measure_home(h_freqs_hz=z["freqs_hz"], h_angles_deg=z["h_angles_deg"], h_spl_db=z["spl_h_db"],
                                v_freqs_hz=z["freqs_hz"], v_angles_deg=z["v_angles_deg"], v_spl_db=z["spl_v_db"],
                                policy=hm.HOME_POLICY_V1)
            key = hm.measurement_order_key(m, artifact_id=design)
            tag = (design, len(z["freqs_hz"]), round(float(m.h.rms.value or -1), 6))
            if tag in seen:
                continue
            seen.add(tag)
            rows.append((key.worst_plane_rms_deg if key.worst_plane_rms_deg is not None else math.inf,
                         design, m, len(z["freqs_hz"]), size_of(npz), npz.relative_to(ROOT).as_posix()))
    rows.sort(key=lambda r: (r[0], r[1]))

    def plane(p):
        if p.status != hm.STATUS_VALID:
            return f"{p.status}"
        return f"{p.mean.value:.2f} +/- {p.rms.value:.2f}"

    lines = ["# W1 readout - Home leaders and refill arms (verify tier)", "",
             f"Policy `HOME_POLICY_V1`, profile id `{hm.measurement_profile_id(hm.HOME_POLICY_V1)}`.",
             "Headline width: first connected -6 dB crossing (D-05). Research readout, not production scoring.", "",
             "| Rank | Design | H (deg) | V (deg) | Worst RMS | Bins | Size W x H x D mm | Status | Response |",
             "|---|---|---|---|---|---|---|---|---|"]
    for i, (w, design, m, nb, size, path) in enumerate(rows, 1):
        worst = "-" if math.isinf(w) else f"{w:.2f}"
        lines.append(f"| {i} | `{design}` | {plane(m.h)} | {plane(m.v)} | {worst} | {nb} | {size} | {m.status} | `{path}` |")
    (HERE / "W1_READOUT.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(lines[:14]))


if __name__ == "__main__":
    main()
