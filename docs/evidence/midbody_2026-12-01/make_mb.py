r"""Mid-body H wall-angle mechanism study (owner-authorized 2026-12-01: 6 evaluations M1-M6 + required parent controls).

Family `sculpted_rosse_dir_v2p_midbody_v1` on the two frozen finalists (v04 / v07 + z22/e50/r17.5 H throat waist).
Every config: rear_res_factor 4.0 (owner: new default for this lineage; measured on q10/v04 in P2) and a dense 1/12-octave
grid 300-8000 Hz (solve.freq_grid; ~58 points) so a removed dip is distinguishable from a dip moved between samples.
The saved finalist responses are on the 18-point grid -> NOT grid-compatible, so each parent gets a neutral control
(dangle 0 = parent geometry bit-for-bit) on the same grid and mesh. Scored with --brief = 80x50 H-priority brief.

    .venv\Scripts\python.exe -B docs/evidence/midbody_2026-12-01/make_mb.py stage1      # C1, M1-M4 (v04), C2 (v07)
    .venv\Scripts\python.exe -B docs/evidence/midbody_2026-12-01/make_mb.py stage2 --dangle D [--center C --span S]
"""
from __future__ import annotations

import argparse
import copy
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "examples" / "typologies" / "midbody_2026-12-01"
PARENTS = {
    "v04w": (ROOT / "examples/typologies/v04_hthroat_2026-12-01/v04_hthroat__g_z22_e50_r17p5.yaml",
             ROOT / "runs/20261201T065511Z-screen-89f7e9/designs/fe4c45e1dbcc/design.json"),
    "v07w": (ROOT / "examples/typologies/v04_hthroat_2026-12-01/v07_hthroat__g_z22_e50_r17p5.yaml",
             ROOT / "runs/20261201T070202Z-screen-8ff202/designs/6bb9fa649900/design.json"),
}
GRID = {"lo_hz": 300.0, "hi_hz": 8000.0, "points_per_octave": 12}
REAR = 4.0


def write(name, parent, dangle, center, span, note, apex_margin=None):
    from hornlab_search.design.generators import sculpted_rosse_dir_v2p_midbody_family as M
    src, design = PARENTS[parent]
    c = yaml.safe_load(src.read_text(encoding="utf-8"))
    pspec = json.loads(design.read_text())["params"]["grid"]
    c["generator"] = {"name": "grid", "seed_policy": "explicit", "n_phi": 49, "n_s": 96, "span": "quarter",
                      "size_policy": "report_only", "wall_thickness_mm": 3.0,
                      "rows": {"type": M.KIND, "parent_spec": pspec}}
    if apex_margin is not None:
        c["generator"]["rows"]["apex_margin_mm"] = float(apex_margin)
    knobs = {"g_mb_dangle_deg": float(dangle), "g_mb_center_mm": float(center), "g_mb_span_mm": float(span)}
    c["bounds"] = {k: {"lo": v, "hi": v, "search": False} for k, v in knobs.items()}
    c["seed_params"] = dict(knobs)
    c["mesh"]["rear_res_factor"] = REAR
    c.setdefault("solve", {})["freq_grid"] = dict(GRID)
    c["name"] = f"mb_{parent}__{name}"
    c["description"] = (f"2026-12-01 mid-body H wall-angle mode ({note}) on {parent} = {design.parent.name} + frozen "
                        f"z22/e50/r17.5 throat waist: dangle {dangle:+g} deg at z {center:g} mm, span {span:g} mm. "
                        "rear 4.0 (lineage default), 1/12-oct grid 300-8000 Hz. Scored with --brief "
                        "room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.")
    OUT.mkdir(parents=True, exist_ok=True)
    p = OUT / f"{c['name']}.yaml"
    p.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8", newline="\n")
    return p


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("stage", choices=("stage1", "stage1b", "stage2"))
    ap.add_argument("--apex-margin", type=float, default=None)
    ap.add_argument("--dangle", type=float)
    ap.add_argument("--center", type=float, default=85.0)
    ap.add_argument("--span", type=float, default=50.0)
    a = ap.parse_args(argv)
    made = []
    if a.stage == "stage1":
        made.append(write("C1_neutral", "v04w", 0.0, 90.0, 60.0, "neutral control"))
        made.append(write("M1_pos4", "v04w", 4.0, 90.0, 60.0, "M1 gentle positive"))
        made.append(write("M2_neg4", "v04w", -4.0, 90.0, 60.0, "M2 gentle negative"))
        made.append(write("M3_pos8", "v04w", 8.0, 90.0, 60.0, "M3 stronger positive"))
        made.append(write("M4_neg8", "v04w", -8.0, 90.0, 60.0, "M4 stronger negative"))
        made.append(write("C2_neutral", "v07w", 0.0, 90.0, 60.0, "neutral control"))
    elif a.stage == "stage1b":   # owner 08:34 "try both": A = mid-body window, B = Keele last-third window
        made.append(write("A1_neg8_c90", "v04w", -8.0, 90.0, 60.0, "A1 mid-body window, research sign"))
        made.append(write("A2_neg12_c90", "v04w", -12.0, 90.0, 60.0, "A2 mid-body window, stronger"))
        made.append(write("B1_neg8_c105", "v04w", -8.0, 105.0, 50.0, "B1 Keele last-third window", apex_margin=15.0))
        made.append(write("B2_neg12_c105", "v04w", -12.0, 105.0, 50.0, "B2 Keele last-third window, stronger", apex_margin=15.0))
    else:
        tag = f"{'pos' if a.dangle > 0 else 'neg'}{abs(a.dangle):g}"
        made.append(write(f"M5_{tag}", "v07w", a.dangle, 90.0, 60.0, "M5 best v04 mechanism"))
        made.append(write(f"M6_{tag}_c{a.center:g}_s{a.span:g}", "v07w", a.dangle, a.center, a.span, "M6 alternate position/span", apex_margin=a.apex_margin))
    for p in made:
        print(p.relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
