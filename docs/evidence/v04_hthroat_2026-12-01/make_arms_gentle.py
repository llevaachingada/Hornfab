r"""Set 2: GENTLER H-only throat waists on v04 (the first set overshot H to 90-98 deg at 4-5 kHz).

Strength = cut below the parent's H radius x span. Set 1 cut 6-10.5 mm at z 30-35 with the span to 75 mm. Set 2 moves the
waist earlier (z 20-26 mm, where the parent is 19.3-21.4 mm) and shortens the span (end knot 40-60 mm): cuts 1.8-4.4 mm.
Same family, writer and guards as make_arms.py (imported, not copied).

    .venv\Scripts\python.exe -B docs/evidence/v04_hthroat_2026-12-01/make_arms_gentle.py
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_arms as M  # noqa: E402

ARMS2 = {  # name: (waist z, end knot, radius)
    "g_z20_e40_r17p5": (20.0, 40.0, 17.5), "g_z20_e60_r17p5": (20.0, 60.0, 17.5),
    "g_z22_e50_r17p5": (22.0, 50.0, 17.5), "g_z22_e50_r17": (22.0, 50.0, 17.0),
    "g_z24_e40_r17p5": (24.0, 40.0, 17.5), "g_z24_e60_r17p5": (24.0, 60.0, 17.5),
    "g_z26_e40_r17p5": (26.0, 40.0, 17.5), "g_z26_e50_r17": (26.0, 50.0, 17.0),
    "g_z26_e60_r17p5": (26.0, 60.0, 17.5),
}


def main() -> None:
    base = yaml.safe_load(M.SRC.read_text(encoding="utf-8"))
    made = json.loads((M.HERE / "arms.json").read_text()) if (M.HERE / "arms.json").exists() else {}
    for name, (z, end, r) in ARMS2.items():
        t = {"h_waist": {"knots_mm": [M.A_MM, z, end], "radius_mm": r, "curvature_per_mm": 0.008, "end_offset_mm": 0.0}}
        c = copy.deepcopy(base)
        c["generator"] = M.generator(t)
        c["bounds"] = {"g_dst_h_radius_mm": {"lo": r, "hi": r, "search": False}}
        c["seed_params"] = {"g_dst_h_radius_mm": r}
        c["name"] = f"v04_hthroat__{name}"
        c["description"] = (f"2026-12-01 set 2 (gentler) H-only throat waist on v04 (5c54310f27b4): {r} mm H radius at z {z} "
                            f"mm, knots {M.A_MM}/{z}/{end}. Scored with --brief room_400box_80x50_hconst_hf1440_v11cd_2026-12-01.")
        p = M.OUT / f"v04_hthroat__{name}.yaml"
        p.write_text(yaml.safe_dump(c, sort_keys=False), encoding="utf-8", newline="\n")
        h = copy.deepcopy(c)
        h["name"] = f"v04_hthroat__{name}__hf16_e8"
        h["mesh"]["epw"] = 8.0
        h["target"]["band_hi_hz"] = M.HF_GRID["hi_hz"]
        if isinstance(h.get("brief"), dict):
            h["brief"]["target"]["band_hi_hz"] = M.HF_GRID["hi_hz"]
            h["brief"]["name"] = f"{h['brief']['name']}__xband16k_diag"
        h.setdefault("solve", {})["freq_grid"] = dict(M.HF_GRID)
        h["description"] = "EXTENDED-BAND DIAGNOSTIC (not a score identity; J NOT comparable): " + c["description"]
        ph = M.OUT / f"v04_hthroat__{name}__hf16_e8.yaml"
        ph.write_text(yaml.safe_dump(h, sort_keys=False), encoding="utf-8", newline="\n")
        made[name] = {"screen": p.relative_to(M.ROOT).as_posix(), "hf": ph.relative_to(M.ROOT).as_posix(), "terms": t,
                      "set": 2}
    (M.HERE / "arms.json").write_text(json.dumps(made, indent=1), encoding="utf-8")
    print(f"{len(ARMS2)} gentle arms written")


if __name__ == "__main__":
    main()
